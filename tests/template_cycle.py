#!/usr/bin/env python3
"""Every template, one after another, in ONE app session (0.3.2): does a
template's run depend on what ran before it?  Loads each template in menu
order (or the reverse), runs it, and lists the ones that do not converge or
show an error dialog; before each load it leaves non-default Solver and
Sweep settings behind (a temperature, the Gummel solver, few iterations,
C-V on, mesh refinement on), which loading a template must clear.  Needs a
display (Linux CI: xvfb-run).

    python3 tests/template_cycle.py               # Run (F5): each template's bias point, 10-20 minutes
    python3 tests/template_cycle.py --sweep       # what F6 runs (sweep, transient, AC), about 2 hours
    python3 tests/template_cycle.py --reverse     # the menu backwards
    python3 tests/template_cycle.py --max 600     # seconds per template before it is stopped (default 900)
"""
import os, sys, time, json, re, tempfile, traceback, argparse
import numpy as np

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--sweep", action="store_true"); ap.add_argument("--reverse", action="store_true")
ap.add_argument("--max", type=float, default=900.); ap.add_argument("--only", nargs="*", default=None)
ap.add_argument("--no-leftovers", action="store_true", help="do not leave non-default settings before each load")
a = ap.parse_args()
TMP = tempfile.mkdtemp(prefix="semisim_cycle_")
os.environ["HOME"] = TMP; os.environ["SEMISIM_SETTINGS"] = os.path.join(TMP, "settings.json")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import main as M  # noqa: E402

ERR = []
M.messagebox.showerror = lambda *x, **k: ERR.append(("error dialog",) + x)
M.messagebox.showwarning = lambda *x, **k: ERR.append(("warning dialog",) + x)
M.messagebox.showinfo = lambda *x, **k: None
M.messagebox.askyesno = lambda *x, **k: True
M.messagebox.askyesnocancel = lambda *x, **k: False
app = M.App()


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.update(); time.sleep(0.02)


def wait(tmax):
    t0 = time.time()
    while app.busy and time.time() - t0 < tmax:
        pump(0.3)
    if app.busy:
        app._stop(); t1 = time.time()
        while app.busy and time.time() - t1 < 300:
            pump(0.5)
        return False
    pump(0.4); return True


def past_breakdown(app):
    """A sweep with impact ionisation or band-to-band tunnelling on that ended
    early because its last points, past the breakdown, did not converge (the
    open-base BV_CEO sweeps of the BJT design templates stop there by design):
    the number of those points, else 0."""
    try:
        iv = app.ivd; R = iv["R"]; conv = np.asarray(R["conv"], bool)
        sf = float(R.get("stop_fail", float("nan")))
        if sf != sf or not (int(iv.get("models") or 0) & M.M_GEN):
            return 0
        k = np.where(conv)[0]
        return int(len(conv) - k[-1] - 1) if len(k) and conv[:k[-1] + 1].all() else 0
    except Exception:
        return 0


names = [n for _, ns in M.template_groups() for n in ns]
if a.reverse: names = names[::-1]
if a.only: names = [n for n in names if any(o.lower() in n.lower() for o in a.only)]
pump(1.0); out = []; t00 = time.time()
print(f"{len(names)} templates, {'F6 (sweep / transient / AC)' if a.sweep else 'Run (bias point)'}, "
      f"{'reverse' if a.reverse else 'menu'} order, leftovers {'off' if a.no_leftovers else 'on'}", flush=True)
for n in names:
    e0 = len(ERR); t0 = time.time(); mode = "run"
    try:
        if not a.no_leftovers:                     # what an earlier device or the user may have left behind
            app.T.set(350.); app.dc_method.set("gummel"); app.max_g.set(40); app.iv_cap.set(True); app.amr_on.set(True)
        app._load(n); pump(0.3)
        if a.sweep:
            mode = app.run_mode.get(); app._sweep()
        else:
            app._run()
        fin = wait(a.max); st = app.sv.get()
    except Exception:
        fin = False; st = "EXCEPTION " + traceback.format_exc()[-300:]
    m = re.search(r"(\d+) of (\d+) points converged", st); pb = 0
    if a.sweep and m:
        pb = past_breakdown(app) if m.group(1) != m.group(2) else 0
        ok = fin and (m.group(1) == m.group(2) or pb > 0)
    elif a.sweep: ok = fin and ("Transient done" in st or "Small-signal AC done" in st)
    else: ok = fin and "CONVERGED" in st and "NOT" not in st
    errs = [str(e)[:240] for e in ERR[e0:]]
    ok = ok and not errs
    out.append(dict(name=n, mode=mode, ok=ok, finished=fin, status=st[:200], s=round(time.time() - t0, 1), errors=errs))
    if pb: out[-1]["past_breakdown"] = pb
    print(("  ok  " if ok else "  BAD ") + f"{out[-1]['s']:7.1f} s  {n}  |  {st[:140]}"
          + (f"  (ended past the breakdown: the last {pb} point(s) did not converge, as it should)" if pb else "")
          + (f"  || {errs}" if errs else "") + ("" if fin else "  (stopped: took too long)"), flush=True)
bad = [r["name"] for r in out if not r["ok"]]
with open(os.path.join(TMP, "template_cycle.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print(f"{len(out) - len(bad)}/{len(out)} templates ok in {(time.time() - t00) / 60:.1f} min"
      + (("  -- BAD: " + "; ".join(bad)) if bad else ""), flush=True)
try: app._quit()
except Exception: pass
sys.exit(1 if bad else 0)
