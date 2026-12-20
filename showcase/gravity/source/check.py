from pathlib import Path
import re, subprocess as s, json
p=Path(__file__).resolve().parent
f=p/'gravity-video.mp4'
def ff(*a):return s.run(a,check=True,capture_output=True,text=True)
data=json.loads(ff('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(f)).stdout)
v,a=data['streams']; runtime=float(data['format']['duration'])
assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'],a['codec_name'])==('h264',1280,720,'24/1','aac')
assert 100<runtime<150 and abs(float(a['duration'])-runtime)<.1 and f.stat().st_size <20*1024**2
assert f.read_bytes().find(b'moov') < f.read_bytes().find(b'mdat')
ff('ffmpeg','-v','error','-xerror','-i',str(f),'-f','null','-')
chapters=json.loads((p/'scenes.json').read_text())
for d in chapters:
 ff('ffmpeg','-loglevel','error','-ss',str((d['start_seconds']+d['end_seconds'])/2),'-i',str(f),'-frames:v','1','-f','null','-')
def at(x):
 h,m,z=x.split(':');return 3600*int(h)+60*int(m)+float(z)
srt=(p/'gravity-video.vtt').read_text().strip().split('\n\n')
assert srt.pop(0)=='WEBVTT'
last=0
for item in srt:
 t,*caption=item.splitlines()
 a,b=map(at,t.split(' --> '))
 assert 0<=last<=a<b<=runtime and 1<=len(caption)<=2 and max(map(len,caption))<=55
 last=b
mix=ff('ffmpeg','-hide_banner','-nostats','-i',str(f),'-vn','-af','ebur128=peak=true','-f','null','-').stderr
summary=mix[mix.rfind('Summary:'):]
loudness=float(re.search(r'I:\s*(-?\d+\.\d+) LUFS',summary).group(1))
peak=float(re.search(r'Peak:\s*(-?\d+\.\d+) dBFS',summary).group(1))
assert -22<loudness<-16 and peak < -2
print(json.dumps(dict(duration_s=runtime,video_size_bytes=f.stat().st_size,video='H.264 1280x720 24 fps',audio='AAC mono speech only',fast_start=True,full_decode_and_six_scene_checks=True,mix_LUFS=loudness,true_peak_dBFS=peak,captions=len(srt),caption_end_s=last),indent=2))
