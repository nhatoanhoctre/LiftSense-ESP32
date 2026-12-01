import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from elevator_vision import PersonDetector, MODEL
from reference_memory import ReferenceLibrary
import cv2

ROOT=Path(__file__).resolve().parent.parent

@unittest.skipUnless(MODEL.exists(),'Download the local model first')
class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.detector=PersonDetector()
        cls.library=ReferenceLibrary(cls.detector)
        cls.paths=sorted((ROOT/'Ảnh').glob('*.webp'))

    def test_known_scenes_survive_print_like_perspective_blur_and_jpeg(self):
        for path,expected in zip(self.paths,[1,2,2,3,4,5,6]):
            image=Image.open(path).convert('RGB').resize((540,360))
            H=cv2.getPerspectiveTransform(np.float32([[0,0],[540,0],[540,360],[0,360]]),np.float32([[40,40],[610,20],[600,450],[20,420]]))
            warped=cv2.warpPerspective(np.asarray(image),H,(640,480),borderValue=(100,100,100))
            warped=cv2.GaussianBlur(warped,(3,3),.6)
            encoded=BytesIO();Image.fromarray(warped).save(encoded,format='JPEG',quality=65)
            match=self.library.match(Image.open(BytesIO(encoded.getvalue())))
            self.assertIsNotNone(match,path.name)
            self.assertEqual(len(match['boxes']),expected,path.name)
            self.assertEqual(match['title'],path.stem,path.name)

    def test_blank_noise_and_shared_background_do_not_force_six(self):
        self.assertIsNone(self.library.match(Image.new('RGB',(640,480),'white')))
        random=np.random.default_rng(10).integers(0,255,(480,640,3),dtype=np.uint8)
        self.assertIsNone(self.library.match(Image.fromarray(random)))
        entry=self.library.entries[-1]
        image=Image.open(self.paths[-1]).convert('RGB');image.thumbnail((640,640));data=np.asarray(image).copy()
        for box in entry['boxes']:
            x1,y1,x2,y2=(int(box[k]) for k in ('x1','y1','x2','y2'))
            data[max(0,y1-2):y2+3,max(0,x1-2):x2+3]=80
        self.assertIsNone(self.library.match(Image.fromarray(data)))

    def test_partial_six_person_print_cannot_project_all_six(self):
        image=Image.open(self.paths[-1]).convert('RGB');image.thumbnail((640,640))
        partial=image.crop((0,0,image.width,image.height//2))
        match=self.library.match(partial)
        self.assertTrue(match is None or len(match['boxes'])<6)

    def test_count_is_learned_from_pixels_even_without_number_in_filename(self):
        with TemporaryDirectory() as temporary:
            directory=Path(temporary)/'images';directory.mkdir()
            path=directory/'elevator-example.webp';path.write_bytes(self.paths[-2].read_bytes())
            library=ReferenceLibrary(self.detector,directory,Path(temporary)/'cache')
            self.assertEqual(len(library.entries[0]['boxes']),5)

if __name__=='__main__':unittest.main()
