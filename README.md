# SegmentationComparison
A method to compare segmentation results against ground truth (if you're lucky) or a different algorithm in QuPath

# Installation
1) Create a python environment with the following packages: qubalab (https://github.com/qupath/qubalab), csbdeep, shapely, (probably more I can't remember, will update when I try this on a new computer)
2) Install the Py4J QuPath extension (https://github.com/qupath/qupath-extension-py4j) via the extension manager
3) Download MatchingIOU.py from here and [matching.py from the Stardist repository](https://github.com/stardist/stardist/blob/main/stardist/matching.py) . Put these in the same folder.

# Usage
1) In a QuPath project, create an annotation around your area of interest (it can be large if you want, we'll do tiling). Save and then duplicate the image (Project tab, right click >` Duplicate image`). Use different segmentation methods in both copies. This can be hand-drawn ground truth in one and an algorithm in another, or a computationally-intensive method in one and a fast method in another. Or just StarDist vs Cellpose, just to see what happens. 
2) In the "better" image, break the hierarchy by altering the annotation in some way or deleting it and recreating it. Then, create tiles using `Analyze >  Tiles & superpixels`. Squares, SLICs, or DoGs are all fine. The main purpose of this is to break a large region into a pieces that can fit in memory. The final result will tell you accuracy per region, so SLICs may possibly give you spatial information. Smaller tiles process faster, but have slightly more edge artifacts. 500 um squares is a reasonable starting place. (If you don't break the hierarchy before tile creation, QuPath will delete your cells). 
3) Save your work (python script reads from saved data, not live)
4) Start the Py4J gateway. 
5) In MatchingIOU.py, write the names of the paired images as a list of lists. The pattern is `[[Img1-Method1, Img1-Method2],[Img2-Method1,Img2-Method2]]`. It will use the first image as "truth" and grab the tiles from that image. Also change the name of the final graph in line 144.
6) Run MatchingIOU.py
7) Reload the data in the first image of each pair.

# Output
The script produces 2 outputs. First, a ROC curve showing accuracy vs IoU threshold. This can be easily changed to any other metric (and is incorrectly labeled `recall` in lines 135-137 because that was what I did first). Second, it calculates the accuracy, recall, precision, and F1 score at a set IoU threshold for each QuPath tile and writes those measurements to the QuPath file. You can view them with the Measurement Maps. You can set the desired threshold (`AccThresh`) in Line 36. 

<img width="1234" height="670" alt="image" src="https://github.com/user-attachments/assets/36560bb5-e382-4686-bac4-ce26c48011a7" />
