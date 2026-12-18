"""python3 scenes.py <framesDir> <out.json> : scene analysis of a recorded GIF (frame diffs, captions, holds, first frame)."""
import sys, json, glob
from PIL import Image, ImageChops, ImageStat
d, out = sys.argv[1], sys.argv[2]
tl = json.load(open(d + '/timeline.json'))
fs = sorted(glob.glob(d + '/f*.jpg'))
prev = None; diffs = []
for f in fs:
    im = Image.open(f).convert('L').resize((200, 200))
    diffs.append(0 if prev is None else ImageStat.Stat(ImageChops.difference(im, prev)).mean[0]); prev = im
first = ImageStat.Stat(Image.open(fs[0]).convert('L')).stddev[0]
caps = []
for x in tl:
    if not caps or caps[-1]['cap'] != x['cap']: caps.append({'cap': x['cap'], 'start_ms': x['t'], 'end_ms': x['t']})
    caps[-1]['end_ms'] = x['t']
cuts = [round(tl[i]['t']) for i, v in enumerate(diffs) if v > 12]
holds = []; run = 0
for i, v in enumerate(diffs):
    run = run + 1 if v < 0.3 else 0
    if run == 15: holds.append(tl[i]['t'])
res = {'frames': len(fs), 'duration_ms': tl[-1]['t'], 'first_frame_contrast': round(first, 1), 'first_frame_is_working_state': first > 25,
       'captions': caps, 'captions_ok': all(c['end_ms'] - c['start_ms'] >= 1500 for c in caps if c['cap']),
       'hard_cuts_ms': cuts, 'still_holds_1s_at_ms': holds}
json.dump(res, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in res.items() if k != 'captions'}), [(c['cap'], c['end_ms'] - c['start_ms']) for c in res['captions']])
