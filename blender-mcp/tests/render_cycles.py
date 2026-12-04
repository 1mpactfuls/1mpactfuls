import bpy, time, os
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
sc.frame_set(24); sc.render.filepath = "/tmp/blender-projects/smoke/render_cycles.png"
t = time.time(); bpy.ops.render.render(write_still=True)
print("CYCLES_OK", round(time.time() - t, 1), "s", os.path.getsize(sc.render.filepath), "bytes", "threads", sc.render.threads)
