import torch
from diffusers import StableDiffusionPipeline # type: ignore
model_path = r"my-models\stable-difussion\v1-5-pruned-emaonly.safetensors"

pipe = StableDiffusionPipeline.from_single_file(
    model_path,
    use_safetensors=True,
    torch_dtype=torch.float32,
    safety_checker=None,
    local_files_only=True
).to("cpu")

prmpt = ""


img = pipe(prmpt, num_inference_steps=10).images[0]

img.save("t1.png")

