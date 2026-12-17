// Crown: two thin rings whose slope changes all the way round, from 15 to 55 degrees from horizontal, so every angle appears twice.
// The outer ring leans outward, the inner ring leans inward. Turn it over after printing: all down-facing surfaces then face up.
// Holes in the base tell a program where the steepest part is, which plate it is, and the scale.

th_min = 15;  // flattest, degrees from horizontal
th_max = 55;  // steepest
cycles = 1;  // sweeps per turn; 1 = each angle once left, once right
t      = 2.0;  // wall thickness, square to the face
H      = 4;  // height of the sloped part
z0     = 2.4;  // slope starts here
bp     = 1.2;  // base ring
R_in   = 17;  // inner radius; must exceed H / tan(th_min)
R_out  = 29;  // outer radius
inner  = true;  // print the inner ring
ph0    = 90;  // direction of the steepest part; 90 = back
id     = 0;  // plate number 0 to 63, as six small holes, low bit first
N      = 720;  // segments
fid_gap = 6;  // distance between the pair of locating holes

function tri(u) = 1 - abs(2 * (u - floor(u)) - 1);          // 0→1→0
function th(phi) = th_max - (th_max - th_min) * tri((phi - ph0) * cycles / 360);

function sec(phi) = let(a = th(phi), w = t / sin(a), d = H / tan(a))
    inner ? [[R_in, 0], [R_out, 0], [R_out, z0], [R_out + d, z0 + H], [R_out + d - w, z0 + H], [R_out - w, z0],
             [R_out - w, bp], [R_in + w, bp], [R_in + w, z0], [R_in + w - d, z0 + H], [R_in - d, z0 + H], [R_in, z0]]
          : [[R_in, 0], [R_out, 0], [R_out, z0], [R_out + d, z0 + H], [R_out + d - w, z0 + H], [R_out - w, z0],
             [R_out - w, bp], [R_in, bp]];

M = len(sec(0));
pts = [for (i = [0 : N - 1]) let(p = 360 * i / N) for (q = sec(p)) [q[0] * cos(p), q[0] * sin(p), q[1]]];
fcs = [for (i = [0 : N - 1]) for (j = [0 : M - 1])
        [i * M + j, ((i + 1) % N) * M + j, ((i + 1) % N) * M + (j + 1) % M, i * M + (j + 1) % M]];

module body() { polyhedron(points = pts, faces = fcs, convexity = 6); }

rm = (R_in + R_out) / 2;
module bottom_marks(id) {
    al = 90 / cycles;
    for (sgn = [-1, 1]) rotate([0, 0, ph0 + sgn * (fid_gap / 2) / rm * 180 / PI]) translate([rm, 0, -1]) cylinder(d = 3, h = bp + 2, $fn = 32);
    for (sgn = [-1, 1]) rotate([0, 0, ph0 + sgn * al]) translate([rm, 0, -1]) cylinder(d = 3, h = bp + 2, $fn = 32);
    for (k = [0 : 5]) if (floor(id / pow(2, k)) % 2 == 1)
        rotate([0, 0, ph0 + al - (5 + k * 3.5) / rm * 180 / PI]) translate([rm, 0, -1]) cylinder(d = 2, h = bp + 2, $fn = 20);
    seg = 360 / cycles / 2;
    for (c = [0 : 2 * cycles - 1]) for (a = [ceil(th_min / 5) * 5 : 5 : th_max]) {
        f = (a - th_min) / (th_max - th_min);
        p = ph0 + c * seg + (c % 2 == 0 ? (1 - f) * seg : f * seg);
        L = (a % 10 == 0) ? 5 : 3;
        rotate([0, 0, p]) translate([R_out - L, -0.4, -1]) cube([L + 0.01, 0.8, 1.6]);
    }
}

module crown(id = 0) { difference() { body(); bottom_marks(id); } }

crown(id);
