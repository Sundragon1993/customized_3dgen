import gradio as gr
# from bake_utils import import_model, bake_normal
import trimesh
from gradio_app_org import export_mesh

def process_meshes(low_poly_filepath, high_poly_filepath):
    # low_poly_obj = import_model(low_poly_filepath, need_uv=True)
    # high_poly_obj = import_model(high_poly_filepath, need_uv=False)
    # print(f"Imported low poly mesh: {low_poly_obj}, {high_poly_obj}")
    mesh = trimesh.load_mesh(low_poly_filepath)
    mesh.export("./tmp_normal/low_poly_mesh.glb", include_normals=False)
    # export_mesh(mesh, "./tmp_normal/", textured=True)
    # mesh = trimesh.load_mesh(high_poly_filepath)
    # img = bake_normal(low_poly_obj, high_poly_obj)
    return "./tmp_normal/low_poly_mesh.glb"

with gr.Blocks(title="Mesh Normal Map Baking") as demo:
    
    # with gr.Row():
        # with gr.Column(scale=3):
        #     image = gr.Image(label='Image', type='pil', image_mode='RGBA', height=290)
            # caption = gr.State(None)
            # with gr.Row():
        # with gr.Column(scale=6):
    with gr.Tabs(selected="normal_map_tab") as tab_demo:
        # with gr.Tab("Image Gen", id="image_gen_tab"):
        #     gr.Markdown("This tab is for image generation tasks.")
        #     gr.Image(label="Image Generation Placeholder")
        with gr.Tab("Normal Map", id="normal_map_tab"):
            with gr.Row():
                with gr.Column():
                    low_poly_mesh = gr.Model3D(label="Low Poly Mesh")
                    high_poly_mesh = gr.Model3D(label="High Poly Mesh")
                with gr.Column():
                    output_mesh = gr.Model3D(label="Baked Normal Map Mesh")
        
            bake_button = gr.Button("Submit", variant="primary")

                            # output_image = gr.Image(label="Baked Normal Map", type="pil")

    bake_button.click(
        fn=process_meshes,
        inputs=[low_poly_mesh, high_poly_mesh],
        outputs=output_mesh
    )

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7861)