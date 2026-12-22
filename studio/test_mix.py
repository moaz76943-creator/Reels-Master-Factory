import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from render import check_voice,check_picture


class MixTests(unittest.TestCase):
    def test_signal_before_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'test.wav'
            for level in (0,1000):
                with wave.open(str(path),'wb') as stream:
                    stream.setparams((1,2,16000,0,'NONE','NONE'))
                    stream.writeframes(level.to_bytes(2,'little')*16000)
                if level:
                    check_voice(path)
                else:
                    with self.assertRaisesRegex(ValueError,'signal'):
                        check_voice(path)
            path.write_bytes(path.read_bytes()[:-100])
            with self.assertRaisesRegex(ValueError,'Truncated'):
                check_voice(path)

    def test_picture(self):
        import json
        video=dict(width=1080,height=1920,avg_frame_rate='30/1',duration='30')
        with patch('render.sp.check_output') as run:
            run.return_value=json.dumps(dict(streams=[video]))
            check_picture('demo.mp4')
            for change in [dict(width=720),dict(duration=27),dict(avg_frame_rate='25/1')]:
                run.return_value=json.dumps(dict(streams=[dict(video,**change)]))
                with self.assertRaises(ValueError):
                    check_picture('demo.mp4')
