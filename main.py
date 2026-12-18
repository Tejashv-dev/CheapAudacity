from pathlib import Path
import subprocess

BASE_DIR = Path(__file__).resolve().parent

# (filename, start_sec, end_sec, fade_in_sec, fade_out_sec, gap_before_sec, gap_after_sec)
clips = [
    ("part1.mp3", 6.0, 72.0, 2.0, 2.0, 0.0, 0.0),
    ("part2.mp3", 32.0, 68.0, 2.0, 2.0, 0.0, 0.0),
    ("part3.mp3", None, None, 1.5, 2.5, 2.0, 1.0),  # 2s gap before, 1s gap after
    ("part4.mp3", 138.0, 187.0, 1.5, 2.5, 0.0, 0.0),
    ("part5.mp3", 23.0, 106.0, 1.5, 2.5, 0.0, 0.0),
    ("part6.mp3", 25.0, 53.0, 1.5, 2.5, 0.0, 0.0),
]
output_file = str(BASE_DIR / "final_output.mp3")

inputs = []
filter_chains = []
concat_labels = []

for i, (file, start, end, fade_in, fade_out, gap_before, gap_after) in enumerate(clips):
    file_path = str(BASE_DIR / file)
    inputs.extend(["-i", file_path])
    
    filters = []
    
    # 1. Trim (handles None safely)
    trim_args = []
    if start is not None:
        trim_args.append(f"start={start}")
    if end is not None:
        trim_args.append(f"end={end}")
    if trim_args:
        filters.append(f"atrim={':'.join(trim_args)}")
    
    filters.append("asetpts=PTS-STARTPTS")
    
    # 2. Leading silence gap (in milliseconds across all channels)
    if gap_before > 0:
        delay_ms = int(gap_before * 1000)
        filters.append(f"adelay=delays={delay_ms}:all=1")
    
    # 3. Fade in (starts after gap_before so silence isn't faded)
    if fade_in > 0:
        filters.append(f"afade=t=in:st={gap_before}:d={fade_in}")
    
    # 4. Fade out (must happen before trailing silence)
    if fade_out > 0:
        if end is not None:
            duration = (end - (start or 0.0)) + gap_before
            fade_out_start = max(gap_before, duration - fade_out)
            filters.append(f"afade=t=out:st={fade_out_start}:d={fade_out}")
        else:
            filters.append(f"areverse,afade=t=in:st=0:d={fade_out},areverse")
    
    # 5. Trailing silence gap
    if gap_after > 0:
        filters.append(f"apad=pad_dur={gap_after}")
    
    chain = f"[{i}:a]{','.join(filters)}[a{i}]"
    filter_chains.append(chain)
    concat_labels.append(f"[a{i}]")

filter_complex = ";".join(filter_chains) + f";{''.join(concat_labels)}concat=n={len(clips)}:v=0:a=1[out]"

cmd = [
    "ffmpeg", "-y",
    *inputs,
    "-filter_complex", filter_complex,
    "-map", "[out]",
    "-c:a", "libmp3lame",
    "-q:a", "2",
    output_file
]

subprocess.run(cmd, check=True)
print(f"Done! Saved to {output_file}")