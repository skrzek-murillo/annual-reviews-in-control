/* Cutter-location dump for geometric replay. It emits CSV text, not NC code. */
description = "CL dump for geometric replay";
vendor = "research"; legal = ""; certificationLevel = 2;
extension = "csv"; setCodePage("ascii");
capabilities = CAPABILITY_MILLING;
tolerance = spatial(0.002, MM);
minimumChordLength = spatial(0.01, MM);
minimumCircularRadius = spatial(0.01, MM);
maximumCircularRadius = spatial(100000, MM);
minimumCircularSweep = toRad(0.01); maximumCircularSweep = toRad(360);
allowHelicalMoves = true; allowedCircularPlanes = undefined;
var f = createFormat({decimals:5});
var last = "";
function row(k, x, y, z, fd) { writeln(k + "," + f.format(x) + "," + f.format(y) + "," + f.format(z) + "," + f.format(fd)); }
function onOpen() { unit = MM; writeln("# units mm"); }
function onSection() {
  writeln("OP," + (getCurrentSectionId() + 1) + "," + tool.number + "," + f.format(tool.diameter) + "," + f.format(tool.cornerRadius) + "," + f.format(toDeg(tool.taperAngle)) + "," + tool.type + "," + f.format(tool.fluteLength) + "," + (currentSection.hasParameter("operation-strategy") ? currentSection.getParameter("operation-strategy") : ""));
  var p = getFramePosition(currentSection.getInitialPosition());
  row("I", p.x, p.y, p.z, 0);
}
function onRapid(x, y, z) { row("R", x, y, z, 0); }
function onLinear(x, y, z, fd) { row("L", x, y, z, fd); }
function onCircular(cw, cx, cy, cz, x, y, z, fd) { linearize(tolerance); }
function onCycle() { writeln("CYC," + cycleType + "," + f.format(cycle.bottom === undefined ? 0 : cycle.bottom)); }
function onCyclePoint(x, y, z) { expandCyclePoint(x, y, z); }
function onCycleEnd() {}
function onSectionEnd() { writeln("END"); }
