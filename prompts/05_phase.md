# Phase 5 - Visualization engine

Run as its own agent task after the previous phase's Walkthrough is verified.

Build interactive 2D diagrams (full screen, pinch zoom, pan, annotations, ask-about-selection) and the full-screen Three.js simulation surface (orbit, pan, zoom, play, pause, restart, timeline scrub, object selection, parameter sliders tied to real equations). Build the Manim pipeline as a worker that renders animations and stores asset references. Implement the pipeline: problem -> model -> variables -> SciPy verification -> scene JSON -> render -> controls -> explanation. Ship at least three verified example simulations (for example projectile motion, a two-body orbit, a vector field). Prove that changing a parameter changes the physics correctly by comparing against SciPy output.
