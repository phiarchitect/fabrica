:type: lesson
:order: 18
:kicker: Mount Angel · Lighting & Photography Clerk
:excerpt: Stitch an 18 km C1 radial valley apron to 1 m LiDAR terrain with zero-noise analytical Cycles aerial perspective and close-up procedural turf cross-fade.
:card_image: _static/mount-angel-site/broad_site_valley_apron.png

====================================================
Seamless Valley Apron & Analytical Cycles Mist
====================================================

.. rubric:: Dissolve the Butte Into the Valley Without a Single Volumetric Firefly.

.. container:: spec-list

   **Source Project**
      Mount Angel Abbey Library & Broad-Site GIS Integration

   **Workshop Role**
      :doc:`Lighting & Photography Clerk </workshop/lighting-photography>`

   **Process Rule**
      Extend high-resolution 1 m LiDAR terrain seamlessly to an 18 km horizon using an exponentially spaced C1 radial apron sharing exact boundary vertices, perimeter RGB color sampling, and Earth curvature drop. Render atmospheric distance haze and height-stratified valley-basin mist analytically via ``max(Is Camera Ray, Is Transmission Ray)`` emission mixes synced to Nishita solar elevation (zero volumetric Monte Carlo noise), and cross-fade terrain within 80 m of the camera from 20 cm aerial imagery into multi-scale procedural turf.

   **Verification Gate**
      ``0.000000 m`` seam delta across all perimeter boundary vertices and a 6-angle HD Cycles lookdev sweep verifying seamless horizon dissolve from dawn through midday and dusk.

   **Vocabulary**
      *C1 Radial Valley Apron* · *Analytical Aerial Perspective* · *Height-Stratified Basin Mist* · *Distance-Blended Ortho-to-Turf*
