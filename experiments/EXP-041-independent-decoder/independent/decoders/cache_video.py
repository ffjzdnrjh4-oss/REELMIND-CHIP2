import sys, json, time
sys.path.insert(0, "/tmp/indep/decoders")
from video_decoder import *
C = dct_matrix()
def full_feats(frames, W, H):
    nby, nbx = H // 8, W // 8
    P, STD, EAC = [], [], []
    for f in frames:
        f = f.astype(np.float64)
        B = f.reshape(nby, 8, nbx, 8)
        T = np.einsum("ui,aibj->aubj", C, B, optimize=True)
        X = np.einsum("aubj,vj->abuv", T, C, optimize=True)   # (nby,nbx,8,8)
        P.append(np.stack([X[:, :, u, v] for (u, v) in POS], axis=-1).astype(np.float32))
        STD.append(B.std(axis=(1, 3)).astype(np.float32))
        E = (X ** 2)
        # energy of the 5x5 low-frequency neighborhood u,v in 0..5 excluding DC
        EAC.append((E[:, :, :6, :6].sum(axis=(2, 3)) - E[:, :, 0, 0]).astype(np.float32))
    return np.stack(P), np.stack(STD), np.stack(EAC)
if __name__ == "__main__":
    man = json.load(open("/tmp/indep/testset/manifest.json"))
    names = sys.argv[1:]
    for e in man["video"]:
        if e["file"][:3] not in names: continue
        W, H = e["canvas"]
        frames, native = read_luma_frames("/tmp/indep/testset/" + e["file"], W, H, "bicubic")
        P, S, E = full_feats(frames, W, H)
        np.savez("/tmp/indep/work/%s_feat.npz" % e["file"][:3], P=P, S=S, E=E)
        print(e["file"], P.shape, flush=True)
