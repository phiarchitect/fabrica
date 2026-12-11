:type: lesson
:order: 17
:kicker: Mount Angel · Surveyor Clerk
:excerpt: Cross-check WGS84 origins and statewide building polygons against 20 cm OSIP aerials and 1 m LiDAR NAVD88 elevations before extruding campus context.
:card_image: _static/mount-angel-site/mount_angel_broad_site_analysis.png

=============================================
20 cm OSIP Aerial & NAVD88 LiDAR Datum Lock
=============================================

.. rubric:: Measure Against the Orthophoto. Never Trust Uncalibrated Coordinates.

.. container:: spec-list

   **Source Project**
      Mount Angel Abbey Library & Broad-Site GIS Integration

   **Workshop Role**
      :doc:`Surveyor Clerk </workshop/surveyor>`

   **Process Rule**
      Never trust 4-decimal WGS84 coordinates (up to ~11 m drift) or raw statewide building footprints without visual orthophoto registration: lock the building origin directly to 20 cm Oregon OSIP aerials in UTM 10N metres, measure any systematic DOGAMI-to-OSIP building polygon offset before extruding neighbor masses, and tie vertical ``Z = 0`` strictly to surveyed 1 m bare-earth DTM NAVD88 elevations.

   **Verification Gate**
      Automated alignment verification confirms ``<= 0.02 m`` crest and footing vertical error, ``0.000000 m`` terrain seam delta, and exact building centroid alignment over 20 cm OSIP aerial imagery.

   **Vocabulary**
      *20 cm OSIP Aerial Calibration* · *DOGAMI-to-OSIP Footprint Offset* · *NAVD88 Datum Lock* · *Survey-True Promontory Registration*
