"""Reference frames for translation. Work from the video stream of each distinct movie on the disc."""
from pathlib import Path
import subprocess
import disc

OUT = Path("work/gfx/frames")


def sample(f, lba, offset, size, name, filters):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "-", "-an", "-vf", filters,
                    str(OUT / (name + "%02d.png"))], input=disc.read(f, lba, size, offset), check=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with disc.ISO.open("rb") as f:
        fs = disc.files(f)
        for layer in ["MV", "MV2"]:
            lba = fs[layer + ".AFS"][0]
            for i, (name, off, size) in enumerate(disc.afs(f, lba)):
                if name in ("MV_N_E", "MV_END", "END_PT", "MV_N_END.sfd"):
                    sample(f, lba, off, size, f"ed{i}_", "fps=1/3,scale=320:176,tile=6x12")
                if name == "sdop.sfd" and layer == "MV":
                    sample(f, lba, off, size, "op", "fps=1,scale=320:224,tile=5x6")
                if name == "staffroll_01":
                    sample(f, lba, off, size, "boat", "fps=2,scale=320:176,tile=4x3")
