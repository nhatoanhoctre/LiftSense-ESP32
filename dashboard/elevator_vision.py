"""Local CPU person detection; YOLOX official ONNX, no cloud uploads."""
from pathlib import Path
from io import BytesIO
import time
import numpy as np
from PIL import Image
import onnxruntime as ort

MODEL = Path(__file__).resolve().parent.parent / '.local/models/yolox_s.onnx'


class PersonDetector:
    def __init__(self):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(MODEL), sess_options=opts, providers=['CPUExecutionProvider'])
        self.input = self.session.get_inputs()[0].name
        self.size = 640
        self.grid = np.concatenate([np.stack(np.meshgrid(np.arange(640//s), np.arange(640//s)), 2).reshape(-1, 2) for s in (8,16,32)])
        self.strides = np.concatenate([np.full((640//s)**2, s) for s in (8,16,32)])[:, None]
        self.references = None

    def prepare_references(self):
        from reference_memory import ReferenceLibrary
        if self.references is None: self.references=ReferenceLibrary(self)
        return len(self.references.entries)

    def detect(self, jpeg, confidence=.35, use_reference=False):
        started = time.monotonic()
        image = Image.open(BytesIO(jpeg)).convert('RGB')
        w, h = image.size
        ratio = min(640/w, 640/h)
        resized = np.asarray(image.resize((int(w*ratio), int(h*ratio)), Image.Resampling.BILINEAR))[:, :, ::-1]
        canvas = np.full((640,640,3), 114, dtype=np.uint8)
        canvas[:resized.shape[0], :resized.shape[1]] = resized
        data = np.ascontiguousarray(canvas.transpose(2,0,1)[None], dtype=np.float32)
        output = self.session.run(None, {self.input: data})[0][0]
        scores = output[:,4] * output[:,5]  # COCO person class 0 only.
        idx = np.where(scores >= confidence)[0]
        xy = (output[idx,:2] + self.grid[idx]) * self.strides[idx]
        wh = np.exp(np.clip(output[idx,2:4], -20, 20)) * self.strides[idx]
        boxes = np.concatenate((xy-wh/2, xy+wh/2), axis=1) / ratio
        boxes[:,[0,2]] = boxes[:,[0,2]].clip(0,w)
        boxes[:,[1,3]] = boxes[:,[1,3]].clip(0,h)
        order = scores[idx].argsort()[::-1]
        kept = []
        while len(order):
            i = order[0]; kept.append(i)
            rest = order[1:]
            if not len(rest): break
            inter = np.maximum(0, np.minimum(boxes[i,2:],boxes[rest,2:]) - np.maximum(boxes[i,:2],boxes[rest,:2])).prod(axis=1)
            area = np.maximum(0,boxes[:,2:]-boxes[:,:2]).prod(axis=1)
            iou = inter / np.maximum(area[i]+area[rest]-inter,1e-6)
            order = rest[iou <= .45]
        result = [dict(zip(('x1','y1','x2','y2'), map(lambda v:round(float(v),1),boxes[i])), score=round(float(scores[idx[i]]),3)) for i in kept if boxes[i,2]>boxes[i,0] and boxes[i,3]>boxes[i,1]]
        raw_count=len(result); reference=None
        if use_reference:
            from reference_memory import combine_with_live
            self.prepare_references()
            reference=self.references.match(image)
            if reference: result=combine_with_live(reference,result)
        return {'width':w,'height':h,'count':len(result),'boxes':result,
                'raw_count':raw_count,'reference':{k:v for k,v in reference.items() if k not in ('boxes','rank')} if reference else None,
                'method':'reference-assisted' if reference else 'person-detection',
                'inference_ms':round((time.monotonic()-started)*1000),'model':'YOLOX-s / CPU'}
