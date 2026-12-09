# -*- coding: utf-8 -*-
"""

"""
from qubalab.qupath import qupath_gateway
from qubalab.images.qupath_server import QuPathServer
from qubalab.objects.object_type import ObjectType
from qubalab.images.labeled_server import LabeledImageServer
import matching
import numpy as np
import math 
import matplotlib.pyplot as plt
from shapely.geometry import shape
from shapely.strtree import STRtree
from collections import defaultdict

T = defaultdict(float)

imgPairs = [["Img1 - InstanSeg","Img2 - XeniumSeg"]]

token = None   # change the value of this variable if you provided a token while creating the QuPath gateway
port = 25333   # change the value of this variable if you provided a different port while creating the QuPath gateway
gateway = qupath_gateway.create_gateway(auth_token=token, port=port)
entry=gateway.entry_point

imglist = entry.getProject().getImageList()
imglist_names = [i.getImageName() for i in imglist]

xvals = np.arange(0.05,1.0,0.05)
TP = dict(zip(xvals,[0]*len(xvals)))
FN = dict(zip(xvals,[0]*len(xvals)))
FP = dict(zip(xvals,[0]*len(xvals)))

downsample = 1
rocs = []
AccThresh = 0.5
padding=10

for imgNames in imgPairs:
    
     #get the servers and imageDatas of the 2 images
    trueidx = imglist_names.index(imgNames[0])
    testidx = imglist_names.index(imgNames[1])
    
    server1=imglist[trueidx].getServerBuilder().build()
    server2=imglist[testidx].getServerBuilder().build()
    
    qupath_server1=QuPathServer(gateway,server1)
    qupath_server2=QuPathServer(gateway,server2)
    
    imgdata1=imglist[trueidx].readImageData()
    imgdata2=imglist[testidx].readImageData()
    
    #get regions from manually curated ('true') image
    regions = qupath_gateway.get_objects(imgdata1,object_type=ObjectType.TILE,converter='geojson')
    
    dets1 = qupath_gateway.get_objects(imgdata1,object_type=ObjectType.DETECTION,converter='geojson')
    dets2 = qupath_gateway.get_objects(imgdata2,object_type=ObjectType.DETECTION,converter='geojson')
    
    objs1 = []
    objs2 = []

    for det in dets1:
        if not 'classification' in det.properties:
            objs1.append(det)
            
    for det in dets2:
        if not 'classification' in det.properties:
            objs2.append(det)
    
    cents1 = [g.centroid for g in [shape(o.geometry) for o in objs1]]
    cents2 = [g.centroid for g in [shape(o.geometry) for o in objs2]]
    
    tree1, tree2 = STRtree(cents1), STRtree(cents2)        

    for idx, region in enumerate(regions,start=1):
        print(f"{idx} out of {len(regions)} tiles")
        
        xmin, ymin, xmax, ymax = shape(region.geometry).bounds
        W, H = qupath_server1.metadata.width, qupath_server1.metadata.height

        local1 = [objs1[i] for i in tree1.query(shape(region.geometry), predicate='contains')]
        local2 = [objs2[i] for i in tree2.query(shape(region.geometry), predicate='contains')]
    
        if len(local1) > 0:
        
           
            # Create the LabeledImageServer. This doesn't create labeled image yet 
            labeled_server1 = LabeledImageServer(qupath_server1.metadata, local1, downsample=downsample)
            label_image1 = labeled_server1.read_region(downsample=downsample, x=max(0,int(xmin)-padding), y=max(0,int(ymin)-padding), width=min(int(xmax-xmin)+2*padding,W-(xmin-padding)), height=min(int(ymax-ymin)+2*padding,H-(ymin-padding)))
            image1_2d=np.squeeze(label_image1)
        
            labeled_server2 = LabeledImageServer(qupath_server2.metadata, local2, downsample=downsample)
            label_image2 = labeled_server2.read_region(downsample=downsample, x=max(0,int(xmin)-padding), y=max(0,int(ymin)-padding), width=min(int(xmax-xmin)+2*padding,W-(xmin-padding)), height=min(int(ymax-ymin)+2*padding,H-(ymin-padding)))
            image2_2d=np.squeeze(label_image2)

            stats_range = matching.matching(image1_2d,image2_2d,xvals)
            
            for thresh, stats in zip(xvals, stats_range):
                if np.isclose(thresh, AccThresh):
                    measurements = {
                        'Matching precision' : stats.precision,
                        'Matching recall' : stats.recall,
                        'Matching accuracy' : stats.accuracy,
                        'Matching F1' : stats.f1             
                        }
                    
                    region['properties'].setdefault('measurements', {}).update(measurements)
                
                TP[thresh] += stats.tp
                FN[thresh] += stats.fn
                FP[thresh] += stats.fp
                
            

            labeled_server1.close()
            labeled_server2.close()
            
        else:
            measurements = {
                'Matching precision' : math.nan,
                'Matching recall' : math.nan,
                'Matching accuracy' : math.nan,
                'Matching F1' : math.nan             
                }
            
            region['properties'].setdefault('measurements', {}).update(measurements)

    
    qupath_gateway.delete_objects(imgdata1, gateway, ObjectType.TILE)
    qupath_gateway.add_objects(regions, imgdata1, gateway)

    imglist[trueidx].saveImageData(imgdata1)

recall=[]
for thresh in xvals:
    recall.append(TP[thresh]/(TP[thresh]+FN[thresh]+FP[thresh]))
    
plt.plot(xvals,recall)
plt.xlabel('IoU threshold')
plt.ylabel('Accuracy')
plt.xlim(0,1)
plt.ylim(0,1)
plt.title('Orion Instanseg vs Xenium Accuracy')
plt.show()
