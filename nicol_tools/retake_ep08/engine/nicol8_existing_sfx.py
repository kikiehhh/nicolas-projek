"""Selected original nonmusical project SFX only, exact source from approved Bayu engine 0352e3a."""
import numpy as np
SR=44100
def _bp_noise(dur, lo, hi, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(int(SR * dur))
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, len(x))
    return y / (np.max(np.abs(y)) + 1e-9)



def make_sfx(name):
    if name=='sundel_voice_laugh':
        from drama_ghost_voice import render
        return render(name,SR).copy()
    rng = np.random.default_rng(abs(hash(name)) % 997)
    def tt(d):
        return np.arange(int(SR * d)) / SR

    def tone(f, d, kind="sine"):
        ph = 2 * np.pi * np.cumsum(np.broadcast_to(np.asarray(f, float), (int(SR * d),))) / SR
        return (2 * ((ph / (2 * np.pi)) % 1) - 1) if kind == "saw" else (np.sign(np.sin(ph)) if kind == "square" else np.sin(ph))
    if name == "ghost_reveal":   # creepy reveal: reversed breathy swell + low drone + detuned high screech
        d = 2.4
        x = tt(d)
        breath = rng.standard_normal(len(x)) * (x / d) ** 2.5
        drone = tone(46, d, "saw") * 0.5 + tone(46.7, d, "saw") * 0.5
        screech = (tone(1720 + 60 * np.sin(2 * np.pi * 7 * x), d) + tone(1810, d)) * np.clip((x - 1.6) / 0.15, 0, 1) * np.exp(-np.clip(x - 1.75, 0, None) / 0.35)
        return 0.22 * breath + 0.18 * drone * np.minimum(1, x / 0.4) + 0.16 * screech
    if name=="tuyul_dbuk":
        x=np.arange(round(SR*.48))/SR
        return (.44*np.sin(2*np.pi*(82*x+25*(1-np.exp(-x*17))/17))*np.exp(-x*10)+.11*np.sin(2*np.pi*285*x)*np.exp(-x*25)).astype(np.float32)
    if name in ("quiet_pipe_drips", "quiet_phone_taps", "quiet_dial_ring", "quiet_knocks"):
        plan={"quiet_pipe_drips":[(.02,1170,.15,.20),(.63,1500,.09,.16),(1.23,1250,.12,.20)],
              "quiet_phone_taps":[(.03,920,.03,.035),(.18,1030,.025,.04)],
              "quiet_dial_ring":[(.33,440,.10,.28),(1.13,440,.10,.27)],
              "quiet_knocks":[(.03,155,.17,.12),(.25,176,.13,.11),(.91,167,.15,.13)]}[name]
        out=np.zeros(round(SR*1.65),np.float32)
        for start,hz,amp,duration in plan:
            tt=np.arange(round(SR*duration),dtype=np.float32)/SR
            if name=="quiet_pipe_drips":
                sig=(np.sin(2*np.pi*(hz*tt-620*tt*tt))+.26*np.sin(2*np.pi*2.02*hz*tt))*np.exp(-29*tt)
            elif name=="quiet_dial_ring":
                sig=(.68*np.sin(2*np.pi*440*tt)+.32*np.sin(2*np.pi*480*tt))*np.minimum(1,(duration-tt)*105)
            else:
                sig=(np.sin(2*np.pi*hz*tt)+.23*np.sin(2*np.pi*3.12*hz*tt))*np.exp(-35*tt)
            idx=round(start*SR)
            out[idx:idx+len(tt)]+=sig*amp*(1-np.exp(-410*tt))
        return out
    rng = np.random.default_rng(abs(hash(name)) % 1000)
    if name == "whoosh":
        d = 0.4
        x = _bp_noise(d, 300, 3500, 3)
        n = len(x)
        e = np.sin(np.linspace(0, np.pi, n)) ** 2
        return 0.35 * x * e
    if name == "step":
        d = 0.09
        x = _bp_noise(d, 80, 900, int(rng.integers(0, 99)))
        return 0.22 * x * np.exp(-np.arange(len(x)) / (SR * 0.02))
    raise ValueError(f'Unknown project sound effect: {name}')

