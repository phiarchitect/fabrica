:type: lesson
:order: 15
:kicker: Mount Angel + PHOTON Studio · Lighting & Photography Clerk
:excerpt: Offload 2560×1440 Cycles films to Direct-TCP RTX 4090/5090 GPUs via studio remote, using container NVMe, OptiX GPU-only execution, binary-halving slot waves, and remote MP4 encoding.
:card_image: _static/remote-gpu-cycles/mount_angel_dawn_clouds_qhd.jpg

===========================================
Remote GPU Cycles & Binary-Halving QHD Runs
===========================================

.. rubric:: From 5 Minutes/Frame on Local CPU to 2.2–3.9 Seconds/Frame at 1440p QHD.

.. container:: spec-list

   **Source Project**
      Mount Angel Abbey Library + ``photon-platform/studio``

   **Workshop Role**
      :doc:`Lighting & Photography Clerk </workshop/lighting-photography>`

   **Process Rule**
      Connect to ephemeral Runpod RTX 4090/5090 (or Vultr L40S) workers via **SSH over exposed TCP** (never the PTY-only ``ssh.runpod.io`` proxy), sync compact ~25 MB scene/script/audio payloads onto local container NVMe (``/root/<repo>``, avoiding ``/workspace`` FUSE errors) with ``studio remote``, enforce OptiX GPU-only tiles (``d.use = d.type == backend`` + GPU OIDN), gate lookdev with a 10-second JPG check, render binary-halving canonical 30 fps slot waves (``stride 4 → 2 → 1``), and encode the QHD MP4 on the Pod's CPU in parallel while the GPU starts the next wave so only the compact ~35 MB MP4 crosses WAN.

   **Verification Gate**
      ``studio remote`` setup, sync, render, and pull run unattended (with ``command(studio)`` / ``command(ssh)`` / ``command(rsync)`` allowed once) delivering ``<= 4 s/frame`` QHD OptiX throughput and an ``ffprobe``-verified ``2560×1440`` ``30.00 fps`` CFR MP4.

   **Vocabulary**
      *Direct-TCP GPU Worker* · *Binary-Halving Slot Grid* · *Remote Pod MP4 Encoding* · *OptiX GPU-Only Execution*
