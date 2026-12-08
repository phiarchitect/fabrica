:type: lesson
:order: 16
:kicker: Mount Angel · Lighting & Photography Clerk
:excerpt: Split Camera/Glossy celestial stars and perspective-projected clouds from a lifted moonlit Diffuse GI dome, sizing star cores to 2–3 px so OpenImageDenoise preserves them.
:card_image: _static/remote-gpu-cycles/mount_angel_midnight_stars_qhd.jpg

==========================================
Celestial Sky Camera/GI Split & OIDN Stars
==========================================

.. rubric:: Deep Starry Skies Outside. Poetic Silver-Moonlit Architecture Inside.

.. container:: spec-list

   **Source Project**
      Mount Angel Abbey Library

   **Workshop Role**
      :doc:`Lighting & Photography Clerk </workshop/lighting-photography>`

   **Process Rule**
      For 24-hour Midnight-to-Midnight architectural sun studies, split the World shader via ``max(Is Camera Ray, Is Glossy Ray)``: render true-latitude Polaris-rotating Voronoi stars and perspective-projected drifting cirrus clouds strictly on camera/glossy rays (zero Cycles GI fireflies), size procedural star cores to 2–3 px (``Scale 62/130``, ``From Max 0.088/0.080``) so OpenImageDenoise preserves them, and feed a gently lifted silver-sapphire night dome plus a soft directional ``Moon_Light`` SUN lamp to the diffuse GI branch so sleeping interiors remain legible in moonlight.

   **Verification Gate**
      A 10-second 4-frame QHD JPG visual check (``00:00``, ``02:00``, ``04:30``, ``22:30``) confirms wheeling stars, drifting moonlit & rose-gold clouds, a softly legible vaulted interior, and zero fireflies.

   **Vocabulary**
      *Camera/GI World Split* · *OIDN-Safe Star Core* · *Perspective-Projected Cloud Plane* · *Sidereal Pole Rotation*
