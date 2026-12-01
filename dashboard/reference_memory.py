"""Verify known printed demo scenes with SIFT + RANSAC, never file-name counts.

Every person region must contain matching features and remain visible. Shared
elevator backgrounds alone are insufficient. Cache derives boxes from YOLOX.
"""
from pathlib import Path
from io import BytesIO
import hashlib, json
import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent.parent

class ReferenceLibrary:
    def __init__(self, detector, directory=None, cache=None):
        cv2.setNumThreads(2)
        self.sift=cv2.SIFT_create(nfeatures=3500,contrastThreshold=.02)
        self.matcher=cv2.BFMatcher(cv2.NORM_L2)
        self.entries=[]
        directory=Path(directory) if directory else ROOT/'Ảnh'
        cache=Path(cache) if cache else ROOT/'.local/reference-memory'
        cache.mkdir(parents=True,exist_ok=True)
        for path in sorted(directory.glob('*.webp')):
            source=path.read_bytes()
            digest=hashlib.sha256(source+b'YOLOX-s-reference-v1-640-confidence035').hexdigest()
            npz=cache/(digest+'.npz'); meta=cache/(digest+'.json')
            try:
                info=json.loads(meta.read_text(encoding='utf-8'))
                with np.load(npz,allow_pickle=False) as data:
                    points=data['points'].copy(); descriptors=data['descriptors'].copy()
            except (OSError,ValueError,KeyError):
                im=Image.open(BytesIO(source)).convert('RGB'); w,h=im.size
                # These are model detections on the original image, not numeric labels.
                detected=detector.detect(source,.35,use_reference=False)
                im.thumbnail((640,640)); gray=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY)
                keypoints,descriptors=self.sift.detectAndCompute(gray,None)
                if descriptors is None: continue
                points=np.float32([k.pt for k in keypoints])
                boxes=[{**b,'x1':b['x1']*im.width/w,'x2':b['x2']*im.width/w,
                              'y1':b['y1']*im.height/h,'y2':b['y2']*im.height/h} for b in detected['boxes']]
                info={'width':im.width,'height':im.height,'boxes':boxes,'source_sha256':hashlib.sha256(source).hexdigest()}
                np.savez_compressed(npz,points=points,descriptors=descriptors)
                meta.write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
            self.entries.append({**info,'title':path.stem,'points':points,'descriptors':descriptors})

    def match(self, image):
        if not self.entries: return None
        gray=cv2.cvtColor(np.asarray(image.convert('RGB')),cv2.COLOR_RGB2GRAY)
        kp,desc=self.sift.detectAndCompute(gray,None)
        if desc is None or len(kp)<18: return None
        query=np.float32([k.pt for k in kp]); w,h=image.size
        frame=np.float32([[0,0],[w,0],[w,h],[0,h]])
        candidates=[]
        for entry in self.entries:
            pairs=self.matcher.knnMatch(entry['descriptors'],desc,k=2)
            good=[p[0] for p in pairs if len(p)==2 and p[0].distance<.72*p[1].distance]
            if len(good)<18 or not entry['boxes']: continue
            src=entry['points'][[m.queryIdx for m in good]]
            dst=query[[m.trainIdx for m in good]]
            H,mask=cv2.findHomography(src,dst,cv2.RANSAC,3,maxIters=2000,confidence=.995)
            if H is None or mask is None or not np.isfinite(H).all(): continue
            inliers=mask.ravel().astype(bool); count=int(inliers.sum())
            if count<18 or count/len(good)<.5: continue
            foreground=[]; projected=[]; valid=True
            foreground_mask=np.zeros(count,dtype=bool)
            inlier_points=src[inliers]
            for b in entry['boxes']:
                points=inlier_points
                inside=(points[:,0]>=b['x1'])&(points[:,0]<=b['x2'])&(points[:,1]>=b['y1'])&(points[:,1]<=b['y2'])
                foreground_mask |= inside
                support=int(inside.sum())
                foreground.append(support)
                if support<3: valid=False; break
                corners=np.float32([[b['x1'],b['y1']],[b['x2'],b['y1']],[b['x2'],b['y2']],[b['x1'],b['y2']]])
                poly=cv2.perspectiveTransform(corners[None],H)[0]
                if not np.isfinite(poly).all() or not cv2.isContourConvex(poly): valid=False; break
                area=abs(cv2.contourArea(poly))
                visible,_=cv2.intersectConvexConvex(poly,frame)
                if area<50 or visible/max(area,1)<.8: valid=False; break
                xy1=np.maximum(poly.min(axis=0),[0,0]); xy2=np.minimum(poly.max(axis=0),[w,h])
                projected.append({'x1':round(float(xy1[0]),1),'y1':round(float(xy1[1]),1),
                                  'x2':round(float(xy2[0]),1),'y2':round(float(xy2[1]),1),
                                  'score':b['score'],'kind':'reference','feature_support':support})
            if not valid or sum(foreground)<12: continue
            if int((~foreground_mask).sum())<4: continue
            # Reject a homography explaining only one small shared piece of the scene.
            hull=cv2.convexHull(dst[inliers]); spread=abs(cv2.contourArea(hull))/(w*h)
            if spread<.06: continue
            corners=np.float32([[0,0],[entry['width'],0],[entry['width'],entry['height']],[0,entry['height']]])
            quad=cv2.perspectiveTransform(corners[None],H)[0]
            if not np.isfinite(quad).all() or not cv2.isContourConvex(quad): continue
            candidates.append({'title':entry['title'],'inliers':count,'foreground_support':foreground,
                               'rank':sum(foreground),'boxes':projected,'quad':quad.tolist(),
                               'inlier_ratio':round(count/len(good),3)})
        candidates.sort(key=lambda item:item['rank'],reverse=True)
        if not candidates: return None
        best=candidates[0]
        if len(candidates)>1 and best['rank']<candidates[1]['rank']*1.4: return None
        return best

def combine_with_live(match, raw_boxes):
    """Known print detections plus live people whose centers are outside the print."""
    boxes=list(match['boxes'])
    quad=np.float32(match['quad'])
    for b in raw_boxes:
        center=((b['x1']+b['x2'])/2,(b['y1']+b['y2'])/2)
        if cv2.pointPolygonTest(quad,center,False)<0:
            boxes.append({**b,'kind':'detected'})
    return boxes
