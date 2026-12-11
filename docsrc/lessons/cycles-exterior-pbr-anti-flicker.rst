:type: lesson
:order: 19
:kicker: Mount Angel · Lighting & Photography Clerk
:excerpt: Eliminate exterior Cycles video flicker by pairing zero-coplanar solids and zero flat-mesh terminator offsets with camera-distance MIP PBR shaders and anti-alias sampling.
:card_image: _static/mount-angel-site/broad_site_pbr_facade.png

===================================================
Zero-Flicker Exterior PBR & Anti-Alias Cycles Craft
===================================================

.. rubric:: Crisp Masonry Up Close. Silky Stability Across Every Frame.

.. container:: spec-list

   **Source Project**
      Mount Angel Abbey Library & Campus Context

   **Workshop Role**
      :doc:`Lighting & Photography Clerk </workshop/lighting-photography>`

   **Process Rule**
      Eliminate exterior Cycles animation flicker across four coupled layers: (1) stagger mating building wings, plinths, cornices, and belfry lintels by 4–12 mm so Cycles BVH sees zero coplanar faces (``open == 0, shared_tangent == 0``); (2) zero ``shadow_terminator_geometry_offset`` and ``shadow_terminator_shading_offset`` on flat architectural meshes (keeping ``0.08`` strictly on curved terrain); (3) craft dedicated camera-distance MIP-attenuated PBR shaders for BOTH hero and adjacent campus buildings (running-bond brick, Spanish terracotta barrel tiles, honed limestone/stucco, reflective dark Fresnel window glass, standing-seam metal/slate roofs, mineral gravel, scored concrete plaza, brushed bronze, vertical timber), always binding Blender 5.2 ``ShaderNodeMix`` RGBA sockets explicitly by socket type; and (4) lock temporal sampling with ``use_animated_seed = True``, ``adaptive_min_samples >= 16``, ``adaptive_threshold <= 0.025``, and Blackman-Harris ``1.65`` filtering.

   **Verification Gate**
      ``open == 0, shared_tangent == 0`` across all adjacent campus buildings plus consecutive-frame Cycles motion checks confirming zero black-polygon pops or surface shimmer.

   **Vocabulary**
      *Zero-Terminator Flat Mesh Rule* · *Camera-Distance Procedural MIP* · *Explicit RGBA Socket Binding* · *Anti-Flicker Temporal Sampling*
