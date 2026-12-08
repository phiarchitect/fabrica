:type: log
:date: 26.341-165500
:author: phi ARCHITECT
:featured: 3
:categories: rendering, gpu-cloud, blender, studio, process
:tags: runpod, rtx-4090, optix, blender-5.2, qhd, mount-angel, studio-remote, celestial-sky, fabrica
:featured_image: _static/remote-gpu-cycles/mount_angel_midnight_stars_qhd.jpg
:featured_image_alt: 2560x1440 QHD Blender 5.2 Cycles OptiX midnight render of Alvar Aalto's Mount Angel Abbey Library showing wheeling stars, wispy moonlit clouds, Mt. Hood, and a silver moonbeam across the curved parapet
:excerpt: Turning 5-minute local CPU frames into 2.2–3.9-second 2560×1440 QHD Cycles OptiX renders on an ephemeral Runpod RTX 4090 — and codifying every hard-won SSH, NVMe, remote MP4 encoding, permission, and celestial-sky lesson into Fabrica and PHOTON Studio.

.. _runpod-rtx4090-qhd-cycles-runbook:

===============================================================================
Ephemeral RTX 4090 Cycles Production: From 5 min/Frame CPU to 2.2 s/Frame QHD
===============================================================================

.. rubric:: Codifying Runpod Direct-TCP GPU Rendering, Binary-Halving 30 fps Slot Waves, Remote Pod MP4 Encoding, and Midnight-to-Midnight Celestial Sky Calibration into ``fabrica`` and ``photon-platform/studio``

The Bottleneck & The Speedup
----------------------------

Rendering Alvar Aalto's Mount Angel Abbey Library in **Blender 5.2.2 LTS Cycles** (``331k`` faces, ``170`` controllable interior fixtures, ``52`` instanced botanical hero trees, ``6`` diffuse / ``32`` transparent bounces) on our local **System76 Thelio R1** (4-core **AMD Ryzen 5 3400G** with integrated Vega graphics, CPU-only Cycles) took **~310 seconds (5.2 minutes) per ``1920×1080`` frame at 32 spp**.

Moving the exact same headless scene onto a rented **Runpod NVIDIA GeForce RTX 4090** (``24 GB VRAM``, ``~$0.40–$0.69/hr``) with Cycles **OptiX** dropped render times to **2.2–3.9 seconds per ``2560×1440`` QHD frame at 48 spp** — roughly an **80×–180× wall-clock speedup** at **2.67× higher pixel×sample quality**, rendering a full **1,441-frame native 30.00 fps Midnight-to-Midnight QHD master film for under \$1**.

.. image:: /_static/remote-gpu-cycles/mount_angel_midnight_stars_qhd.jpg
   :alt: Midnight 2560x1440 QHD OptiX render of Mount Angel Abbey Library under wheeling stars, wispy moonlit clouds, and silver moonlight
   :align: center

| *``12:00 AM`` Midnight QHD frame (`2.6 s` on RTX 4090 OptiX): Polaris-centered sidereal stars, perspective-projected silver moonlit clouds, Mt. Hood through the north clerestory, and a moving silver moonbeam grazing the curved parapet while lifted nocturnal GI keeps Aalto's plaster vault legible.*

Seven Hard-Won Operational Lessons
----------------------------------

Every friction point hit during our first Runpod production run is now permanently automated in ``photon_platform.studio.remote`` (``studio remote``) and recorded in :doc:`/lessons/remote-gpu-cycles-progressive-waves` and :doc:`/lessons/celestial-sky-split-camera-vs-gi`:

1. **Always Copy Runpod's ``SSH over exposed TCP`` — Never the ``ssh.runpod.io`` Proxy**:
   Runpod's Connect panel lists two SSH lines. The top one (``<pod>@ssh.runpod.io``) is a PTY-only proxy explicitly marked *(No support for SCP & SFTP)*; ``rsync`` cannot connect to it. Always copy the second line — **SSH over exposed TCP** (``ssh root@<ip> -p <port>``). ``studio remote`` now detects ``ssh.runpod.io`` automatically and refuses immediately with a clear reminder.

2. **Eliminate Approval Interruptions Upfront (Dedicated Key + Single CLI Prefix)**:
   Create one dedicated passphrase-less key once (``ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_runpod -N ""``) and register ``id_ed25519_runpod.pub`` in Runpod Settings → SSH Public Keys. Add ``command(studio)`` (or ``command(ssh)`` and ``command(rsync)`` / ``command(regex:rsync .*)``) to Antigravity's **Settings → General → Permissions → Allow** list, and invoke one unified ``studio remote setup`` call instead of chaining ad-hoc shell steps.

3. **Sync to Container Local NVMe (``/root/<repo>``), Never ``/workspace`` FUSE**:
   Runpod's ``/workspace`` network mount rejects ``rsync -a`` (``chown`` and ``mkstemp`` return ``Operation not permitted``). Container root overlay storage (``50 GB`` fast local NVMe) accepts clean FUSE-safe pushes via ``rsync -rz --relative --no-perms --no-owner --no-group`` into ``/root/<repo>``. Total scene + scripts + audio payload is typically only **25–35 MB**.

4. **Force Cycles OptiX GPU-Only (Disable CPU Tiles + Enable GPU OIDN)**:
   Leaving CPU checked alongside an RTX 4090 stalls the final tile waiting on slower CPU threads. Always select ``compute_device_type = "OPTIX"``, set ``d.use = (d.type == backend)`` across ``cycles_prefs.devices``, set ``scene.cycles.device = "GPU"``, and enable ``scene.cycles.denoising_use_gpu = True`` + ``scene.render.use_persistent_data = True``.

5. **Encode QHD MP4 Directly on the Pod CPU — Never Pull Multi-GB Raw PNGs Over WAN**:
   Downloading ``1,441`` QHD PNGs (``~5 GB``) over residential WAN (``200–900 KB/s``) takes hours. Installing ``ffmpeg`` + ``fonts-dejavu-core`` during ``studio remote setup`` lets the Pod's 30–48 CPU threads encode the complete ``2560×1440 @ 30.00 fps`` H.264 MP4 in **~65–90 seconds**, reducing the download to **one ``~35–40 MB`` MP4 (~35 seconds)**!

6. **Binary-Halving Canonical 30 fps Slot Waves + Zero-Idle Parallel Encoding**:
   Number frames permanently on the final 30 fps timeline (``0000..1440`` = 1 slot per solar minute = 1 exact video frame). Render ``--stride 4`` (``361f``, ~19 min), snapshot ``manifest_361f.json``, and immediately start ``--wave-subdivide`` (``stride 2`` → ``721f`` → ``stride 1`` → ``1,441f`` native 30 fps) on the GPU **while the Pod CPU encodes and streams the previous wave's MP4**. The RTX 4090 never sits idle for a single second.

7. **10-Second JPG Calibration Gate + Celestial Camera/GI World Split**:
   Before launching hundreds of frames, render 3–4 signature hours on the RTX 4090 (~10 s total), convert to ~100 KB JPEGs on the Pod, pull in 1 second, and inspect visually. For 24-hour starry skies:

   - Split the World shader via ``max(Is Camera Ray, Is Glossy Ray)`` so procedural stars and perspective-projected drifting clouds never introduce Cycles GI fireflies.
   - Size Voronoi star cores to **2–3 px** (``Scale 62 / 130``, ``From Max 0.088 / 0.080``) so OpenImageDenoise preserves them instead of erasing 1-pixel dots as fireflies.
   - Drive the Diffuse GI branch with a softly lifted sapphire-silver night dome (``Strength ~0.78``) plus a directional soft ``Moon_Light`` SUN lamp so sleeping interiors read gracefully while the direct night sky stays deep midnight blue.

.. image:: /_static/remote-gpu-cycles/mount_angel_dawn_clouds_qhd.jpg
   :alt: 04:30 AM Summer Solstice QHD OptiX render showing rising golden sun beside Mt. Hood and rose-slate wispy dawn clouds through the curved North Daylight Scoop
   :align: center

| *``04:30 AM`` Dawn QHD frame (`2.1 s` on RTX 4090 OptiX): the rising solstice sun peeks beside Mt. Hood in the north clerestory, washing Aalto's curved plaster vault in copper-gold while rose-slate wispy clouds drift overhead.*

Reusable Command Pattern (Next Production Run)
----------------------------------------------

.. code-block:: bash

   # 1. One-call Pod bootstrap (Blender 5.2.2 LTS + ffmpeg + fonts + headless libs)
   studio remote setup "ssh root@<ip> -p <port>"

   # 2. Sync compact scene, scripts, and audio onto Pod local NVMe (/root/<repo>)
   studio remote sync root@<ip>:<port> /path/to/repo \
       --paths docs/overlays scripts ingetrazo_3d/components src videos/sun_study

   # 3. Run 10-second 4-frame JPG lookdev check -> then binary-halving QHD waves
   studio remote exec root@<ip>:<port> "blender-5.2 --background --python ..."

   # 4. Encode QHD MP4 on Pod CPU and pull ONLY the compact finished .mp4
   studio remote pull root@<ip>:<port> \
       /root/<repo>/videos/sun_study/master_qhd.mp4 videos/sun_study/master_qhd.mp4
