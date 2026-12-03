import bpy, time, os
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 32
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
sc.frame_set(24); sc.render.filepath = "/tmp/blender-projects/smoke/render_eevee.png"
t = time.time(); bpy.ops.render.render(write_still=True)
import gpu; print("GPU", gpu.platform.renderer_get(), gpu.platform.backend_type_get()); print("EEVEE_OK", round(time.time() - t, 1), "s", os.path.getsize(sc.render.filepath), "bytes", "threads", sc.render.threads)
