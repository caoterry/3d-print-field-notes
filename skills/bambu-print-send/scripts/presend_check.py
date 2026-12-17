#!/usr/bin/env python3
"""Read the first layer of a sliced Bambu Studio job before it is sent.

usage: python3 -I presend_check.py SLICED [ORIGINAL.3mf] [--plate N] [--lang en|zh]

SLICED    a plate's G-code, or the sliced file Studio exports
          (File > Export > Export plate sliced file, a .gcode.3mf).
ORIGINAL  the author's untouched project .3mf; adds the check of which
          plate-face settings the author changed and whether they still apply.

Prints a short block meant to be pasted as it is into the message sent to the
user before sending. A line with a warning sign means: stop and tell the user
first. Exit code 0 = nothing to stop for, 2 = stop, 1 = could not read input.
Read-only on its inputs.

Why it exists: an author's preset made for small bins kept a concentric first
layer on a 246 mm wide panel. The pre-slice report listed the change, it was
passed over, and the plate face tore where the rings close and where rings
were filled in late.
"""
import collections
import json
import math
import os
import re
import shutil
import sys
import tempfile
import zipfile

# Process settings that decide how the face on the plate is laid down.
PLATE_KEYS = ['bottom_surface_pattern', 'initial_layer_speed', 'initial_layer_infill_speed',
              'initial_layer_line_width', 'initial_layer_print_height', 'elefant_foot_compensation',
              'initial_layer_acceleration', 'raft_layers']
# Adhesion-related settings: shown as a note, never a stop.
NOTE_KEYS = ['brim_type', 'brim_width', 'bottom_shell_layers']
DEFAULT_BOTTOM = ('monotonic', 'monotonicline')
NOT_PART = ('Skirt', 'Brim', 'Support', 'Support interface', 'Support transition', 'Prime tower')
EDGE_NOTE_MM = 10.0

T = {
    'en': {
        'pattern_ok': 'First-layer pattern: {0} (system default)',
        'pattern_bad': 'First-layer pattern: {0}  ⚠ the system default is monotonic',
        'face': 'Plate face: about {0:.0f} cm²; part footprint {1:.0f} × {2:.0f} mm, nearest plate edge {3:.1f} mm',
        'edge_note': '  (note: under {0:.0f} mm)',
        'other': 'Also on the plate: {0}, nearest plate edge {1:.1f} mm, {2} the part\'s footprint',
        'inside': 'inside', 'outside': 'outside',
        'speed': 'First layer: walls {0}, infill {1} mm/s; line width {2}; layer height {3}',
        'preset': 'Author\'s preset: {0}',
        'preset_note': '  (note: not a system preset; go through the author\'s changes one by one)',
        'none': 'Plate-face settings the author changed: none',
        'changed': 'Author changed a plate-face setting: {0}={1}; this slice uses {2}',
        'live': '  ⚠ still in effect', 'reverted': ' (reverted)',
        'notes': 'Author changed, adhesion-related (note): {0}',
        'w_pattern': 'the first-layer pattern is not the default',
        'w_live': 'a plate-face setting the author changed is still in effect ({0})',
        'stop': 'RESULT: ⚠ STOP, do not send yet: {0}',
        'ok': 'RESULT: nothing to stop for',
        'sep': '; ', 'join': ', ',
    },
    'zh': {
        'pattern_ok': '首层走法：{0}（系统默认）',
        'pattern_bad': '首层走法：{0}  ⚠ 系统默认是 monotonic',
        'face': '贴板面：约 {0:.0f} cm²；件占 {1:.0f} × {2:.0f} mm，离板边最近 {3:.1f} mm',
        'edge_note': '  （提示：不到 {0:.0f} mm）',
        'other': '板上还有：{0}，离板边最近 {1:.1f} mm，在件的范围{2}',
        'inside': '内', 'outside': '外',
        'speed': '首层：墙 {0}，填充 {1} mm/s；线宽 {2}；层高 {3}',
        'preset': '作者的预设：{0}',
        'preset_note': '  （提示：不是系统预设，作者的改动要逐项看）',
        'none': '作者改过的贴板面设置：没有',
        'changed': '作者改过贴板面的设置：{0}={1}；这份切片里用的是 {2}',
        'live': '  ⚠ 还在生效', 'reverted': '（已改掉）',
        'notes': '作者改过、和附着有关的设置（提示）：{0}',
        'w_pattern': '首层走法不是默认',
        'w_live': '作者改的贴板面设置还在生效（{0}）',
        'stop': '结论：⚠ 先停，不发：{0}',
        'ok': '结论：没有要停的项',
        'sep': '；', 'join': '、',
    },
}

NUM = re.compile(r'([XYZEIJ])(-?\d*\.?\d+)')
CFG = re.compile(r'; ([a-z0-9_]+) = (.*)')


def read_gcode(path, zmax=0.45):
    """-> (config dict, {layer_z: [(feature, width, x1, y1, x2, y2), ...]}) for layers up to zmax."""
    cfg, layers = {}, collections.defaultdict(list)
    x = y = 0.0
    z = None
    feat, width = None, 0.45
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if line.startswith(';'):
                if line.startswith('; Z_HEIGHT:'):
                    z = round(float(line.split(':')[1]), 3)
                elif line.startswith('; FEATURE:'):
                    feat = line.split(':', 1)[1].strip()
                elif line.startswith('; LINE_WIDTH:'):
                    width = float(line.split(':')[1])
                else:
                    m = CFG.match(line)
                    if m:
                        cfg[m.group(1)] = m.group(2).strip()
                continue
            c = line[:3]
            if c not in ('G1 ', 'G0 ', 'G2 ', 'G3 '):
                continue
            d = {k: float(v) for k, v in NUM.findall(line.split(';', 1)[0])}
            nx, ny = d.get('X', x), d.get('Y', y)
            if z is not None and z <= zmax and d.get('E', 0.0) > 0 and (nx != x or ny != y):
                if c in ('G2 ', 'G3 '):
                    cx, cy = x + d.get('I', 0.0), y + d.get('J', 0.0)
                    r = math.hypot(x - cx, y - cy)
                    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                    if c == 'G2 ' and a1 >= a0:
                        a1 -= 2 * math.pi
                    if c == 'G3 ' and a1 <= a0:
                        a1 += 2 * math.pi
                    n = max(2, int(abs(a1 - a0) * r / 0.3))
                    px, py = x, y
                    for i in range(1, n + 1):
                        a = a0 + (a1 - a0) * i / n
                        qx, qy = cx + r * math.cos(a), cy + r * math.sin(a)
                        layers[z].append((feat, width, px, py, qx, qy))
                        px, py = qx, qy
                else:
                    layers[z].append((feat, width, x, y, nx, ny))
            x, y = nx, ny
    return cfg, layers


def main(argv):
    args, lang, plate = [], 'en', 1
    it = iter(argv)
    for a in it:
        if a == '--lang':
            lang = next(it, 'en')
        elif a == '--plate':
            plate = int(next(it, '1'))
        else:
            args.append(a)
    if not args or lang not in T:
        sys.stderr.write(__doc__)
        return 1
    t = T[lang]
    sliced, original = args[0], (args[1] if len(args) > 1 else None)
    tmp = None
    try:
        if zipfile.is_zipfile(sliced):
            tmp = tempfile.mkdtemp(prefix='presend_')
            member = 'Metadata/plate_%d.gcode' % plate
            with zipfile.ZipFile(sliced) as z, open(os.path.join(tmp, 'plate.gcode'), 'wb') as out:
                out.write(z.read(member))
            sliced = os.path.join(tmp, 'plate.gcode')
        cfg, layers = read_gcode(sliced)
    except (OSError, KeyError, zipfile.BadZipFile) as e:
        sys.stderr.write('presend_check: cannot read the sliced file: %s\n' % e)
        return 1
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    if not layers:
        sys.stderr.write('presend_check: no first-layer extrusion found (is this Bambu Studio G-code?)\n')
        return 1

    warn = []
    pat = cfg.get('bottom_surface_pattern', '?')
    if pat in DEFAULT_BOTTOM:
        print(t['pattern_ok'].format(pat))
    else:
        print(t['pattern_bad'].format(pat))
        warn.append(t['w_pattern'])

    first = layers[sorted(layers)[0]]
    nums = [float(v) for v in re.findall(r'-?[\d.]+', cfg.get('printable_area', '0x0,256x0,256x256,0x256'))]
    bx0, bx1, by0, by1 = min(nums[0::2]), max(nums[0::2]), min(nums[1::2]), max(nums[1::2])
    part, others = [1e9, 1e9, -1e9, -1e9], {}
    face_len, face_w = 0.0, 0.5
    for f, w, x1, y1, x2, y2 in first:
        box = others.setdefault(f, [1e9, 1e9, -1e9, -1e9]) if f in NOT_PART else part
        box[0], box[1] = min(box[0], x1, x2), min(box[1], y1, y2)
        box[2], box[3] = max(box[2], x1, x2), max(box[3], y1, y2)
        if f == 'Bottom surface':
            face_len += math.hypot(x2 - x1, y2 - y1)
            face_w = w

    def margin(b):
        return min(b[0] - bx0, b[1] - by0, bx1 - b[2], by1 - b[3])

    if part[0] < 1e8:
        m = margin(part)
        print(t['face'].format(face_len * face_w / 100, part[2] - part[0], part[3] - part[1], m)
              + (t['edge_note'].format(EDGE_NOTE_MM) if m < EDGE_NOTE_MM else ''))
    for f, b in others.items():
        out = part[0] > 1e8 or b[0] < part[0] or b[1] < part[1] or b[2] > part[2] or b[3] > part[3]
        print(t['other'].format(f, margin(b), t['outside'] if out else t['inside']))
    print(t['speed'].format(cfg.get('initial_layer_speed'), cfg.get('initial_layer_infill_speed'),
                            cfg.get('initial_layer_line_width'), cfg.get('initial_layer_print_height')))

    if original:
        try:
            c = json.loads(zipfile.ZipFile(original).read('Metadata/project_settings.config'))
        except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
            sys.stderr.write('presend_check: cannot read the original project: %s\n' % e)
            return 1

        def val(k):
            v = c.get(k)
            return str(v[0] if isinstance(v, list) and v else v)

        diffs = (c.get('different_settings_to_system') or [''])[0].split(';')
        name = str(c.get('print_settings_id'))
        print(t['preset'].format(name) + ('' if '@BBL' in name else t['preset_note']))
        hit = [k for k in PLATE_KEYS if k in diffs]
        live = [k for k in hit if cfg.get(k) == val(k)]
        if not hit:
            print(t['none'])
        for k in hit:
            print(t['changed'].format(k, val(k), cfg.get(k)) + (t['live'] if k in live else t['reverted']))
        if live:
            warn.append(t['w_live'].format(t['join'].join(live)))
        notes = ['%s=%s' % (k, val(k)) for k in NOTE_KEYS if k in diffs]
        if notes:
            print(t['notes'].format('; '.join(notes)))

    print(t['stop'].format(t['sep'].join(warn)) if warn else t['ok'])
    return 2 if warn else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
