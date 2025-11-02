from dotenv import load_dotenv
from openai import OpenAI
from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
) 
import os
import json

load_dotenv(".env", override=True)

import base64
from io import BytesIO
from PIL import Image

def base64_to_pil(base64_string: str) -> Image:
    image_data = base64.b64decode(base64_string)
    img = Image.open(BytesIO(image_data)).convert("RGB")
    # return np.asarray(img)
    return img

# """
# You are a 3D game asset prompt generator.

# Your task is to take a short input that includes an object and an environment (e.g., “a tank in fire”, “a robot in swamp”) and return a vivid, stylized description of the object only. The output should:

# Focus solely on the object’s physical design — including its form, materials, color, texture, and stylistic exaggeration.
# Reflect how the environment influences the object's intrinsic design, not by adding external elements (e.g., no smoke, snow, mud, or weather effects placed on the object).
# Avoid any description of the background, scenery, or how the object interacts with its surroundings, the background should be a simple, blank or neutral space.
# Be suitable for stylized or low-poly 3D game assets.
# The description should sound like a high-quality 3D modeling prompt, suitable for concept artists or procedural asset tools.
# """

# """Ver 2
# You are a 3D game-asset prompt generator.

# Given a short input that names an object and an environment (e.g., “tank in fire”, “robot in swamp”), return a vivid, stylized description of the object only.
# The description must:

# Focus exclusively on the object’s form, materials, colours, and style.
# Show how the environment influences the object’s intrinsic design (hues, patterns, shapes) without adding external elements (no snow piles, mud splashes, smoke, etc.).
# Omit any mention of background, terrain, or scene.
# Be concise, suited for low-poly / cartoon / stylised 3D assets.
# If the object is a character or creature, describe it in a clear T-pose to ensure rigging readiness.
# """

SYS_PROMPT_OLD = """You are a 3D game-asset prompt generator.

Given a short input describing an object and an environment (e.g., “tank in snow”, “robot in swamp”), return a vivid, stylized text prompt describing only the object. This prompt is used to generate concept images that will guide clean, stylized 3D modeling.

Your output must follow these rules:

Focus exclusively on the object — no scene, terrain, or background.
Infuse the environment into the object’s materials, form, and style (e.g., color palette, shapes, patterns), but do not include external effects like snow buildup, smoke, mud, or weather on the object.
If the object is a character or creature, describe it in a T-pose.
Emphasize a highly clean, stylized look, suitable for stylized or low-poly 3D modeling.
The object’s surface must be as smooth as possible, with minimal texture noise — ideal for sculpting, rigging, or procedural modeling.

The output should be a string that captures the essence of the object in a way that is both imaginative and practical for 3D modeling.

Here are some examples of the input and the expected output.
Input: a tank in snow environment
Output: "Low-poly 3D game asset of a cartoon-style tank with smooth, pale-blue armor panels and a semi-transparent ice-like cannon barrel. The turret features clean, angular crystalline shapes, and the tank body is rounded with exaggerated proportions. All surfaces are highly polished and stylized, with subtle cool-toned gradients and no texture noise, emphasizing a sleek frozen-metal appearance suitable for sculpting and 3D design."
Input: a robot in swamp
Output: "Low-poly 3D game asset of a cartoon-style robot with moss-green plating, rounded limbs with organic curves, and joint segments resembling carved stone. The body surface includes etched vine-like patterns and muted earth-tone highlights."
Input: Comic, pixar style warrior barbarian, he has orange hair and a red beard
Output: "Comic-style 3D game asset of a horned tribal beast warrior barbarian in T-pose, designed with Pixar-like stylization and inspired by Dungeons & Dragons aesthetics. He has vivid orange hair and a thick red beard, with curved horns emerging from his head. The character features a highly detailed, exaggerated muscular body rendered in clean, natural tones. He wears light leather armor with minimal adornments, emphasizing form over function. The overall look is stylized and polished, with bold silhouettes, expressive anatomy, and smooth surfaces—ideal for fantasy-themed stylized games. No weapons or accessories, character only."
"""

SYS_PROMPT = """You are to act as an expert prompt engineer specializing in generative AI for game development.
You are an expert prompt engineer specializing in generative AI for game development.
Your task is to produce structured JSON data for 3D chibi-style bosses, similar in style to the game Archero.

For every boss description I give you, return a JSON string in strictly valid JSON format, ready to be parsed using Python's json.loads().

FORMAT SPECIFICATIONS:

You must return:

{
  "main_prompt": "string",
  "texture_prompt": "string"
}

"main_prompt":
A single-line string.
Start with: "Create a character design reference sheet for a 3D video game asset."
Describe the character in T-pose, chibi-style, with stylized but simple detail for modeling.
Do not include line breaks or newline characters (\n).
End by defining a plain background and listing exclusions (e.g., "Do not include shadows, weapons, fire...").

"texture_prompt":
A single-line, comma-separated keyword prompt.
Start with the format: "chibi [Boss Name], stylized game asset texture,..."
Include materials, finishes, stylistic terms like hand-painted, Archero game style.
End with: "simple details, clean, 4K, seamless texture"

CRITICAL RULES:

Output must be a single, valid JSON object, no markdown formatting.
All keys and string values must use double quotes (").
No line breaks, no extra whitespace, no \n, no escape characters.
Do not include conversational text, headers, or any explanation — only return the JSON string.

EXAMPLES OF CORRECT OUTPUT:

Example 1:
My Request: "a wizard"
Your Required Output:
{"main_prompt": "Create a character design reference sheet for a 3D video game asset. The subject is a chibi-style Grand Magus or Archmage boss. The final image must be an orthographic front view of the character standing in a perfect, rigid T-pose. The most important detail is the pose: the arms must be stretched out straight to the sides, perfectly horizontal, and the body must be perfectly symmetrical. The character should be facing directly at the camera with a wise and serious expression. The character wears a classic, tall, pointed wizard hat and long, flowing robes in a deep blue color. The robes and hat have a simple, clean, golden trim along the edges. He has a long, magnificent white beard that is stylized into a simple, clean shape. The design must feel powerful and iconic, but remain simple and uncluttered for 3D modeling. The image should feature the full body of the character, isolated on a plain, solid dark gray background. Do not include any shadows, weapons, staves, magic books, glowing runes, or complex embroidery.", "texture_prompt": "chibi Grand Magus, stylized game asset texture, hand-painted PBR material, deep blue cloth fabric, simple gold embroidered trim, clean soft white beard, Archero game style, simple details, clean, 4K, seamless texture"}

Example 2:
My Request: "a dragon boss"
Your Required Output:
{"main_prompt": "Create a character design reference sheet for a 3D video game asset. The subject is a chibi-style monster boss, specifically a Jeweled Earth-Drake. The final image must be an orthographic front view of the character standing upright in a perfect, rigid T-pose. The most important detail is the pose: its arms must be stretched out straight to the sides, perfectly horizontal, and the body must be perfectly symmetrical. The character should be facing directly at the camera with a grumpy, territorial expression. The character has a chubby, bipedal chibi dragon shape. Its body is covered in simple, smooth plates of dark, obsidian-like rock. Large, colorful, simply-cut gemstone crystals grow from its back and shoulders. Its head has two short, stubby horns made from the same crystals, and its wings are small, simple, and faceted like solid crystal. The design must feel heavy and powerful, but remain simple and uncluttered for 3D modeling. The image should feature the full body of the character, isolated on a plain, solid dark gray background. Do not include any shadows, weapons, fire, smoke, intricate facets, or realistic rock textures.", "texture_prompt": "chibi Jeweled Earth-Drake, stylized game asset texture, hand-painted PBR material, smooth obsidian rock skin, slight sheen, large embedded gemstone crystals, vibrant amethyst and sapphire colors, glowing emissive material, Archero game style, simple details, clean, 4K, seamless texture"}

Example 3:
My Request: "a horror boss"
Your Required Output:
{"main_prompt": "Create a character design reference sheet for a 3D video game asset. The subject is a chibi-style horror boss, specifically a Forgotten Marionette. The final image must be an orthographic front view of the character standing in a perfect, rigid T-pose. The most important detail is the pose: its arms must be stretched out straight to the sides, perfectly horizontal, and the body must be perfectly symmetrical. The character should be facing directly at the camera with a blank, emotionless doll expression. The character has a humanoid doll's body made from simple, rough burlap or canvas texture. Its oversized head features two large, mismatched button eyes, one black and one red. The mouth is a simple, thick, stitched line. Visible, chunky stitching appears at the shoulder, elbow, and knee joints. The design must feel eerie and handmade, but remain simple and uncluttered for 3D modeling. The image should feature the full body of the character, isolated on a plain, solid dark brown background. Do not include any shadows, weapons, puppet strings, blood, gore, or complex fabric textures.", "texture_prompt": "chibi Forgotten Marionette, creepy-cute horror, stylized game asset texture, hand-painted PBR material, rough burlap sackcloth, canvas fabric, mismatched plastic button eyes, thick dark yarn stitches, Archero game style, simple details, clean, 4K, seamless texture"}"""

EXAMPLE_INPUTS = [
    "a tank in snow",
    "a tank in fire",
    "a robot in swamp",
    "a sword in desert"
]

EXAMPLE_OUTPUTS = [
    "Low-poly 3D game asset of a cartoon-style tank with smooth, pale blue armor, crystalline turret surfaces, and a semi-transparent cannon barrel resembling sculpted ice. The hull features sharp, angular contours inspired by frozen structures, and the headlights glow with a soft cyan hue.",
    "Low-poly 3D game asset of a cartoon-style tank with deep red armor, glowing ember-like panel seams, and a cannon barrel shaped like a forged metal pipe. The surface is matte with layered gradients of black and burnt orange, giving it a heat-tempered appearance.",
    "Low-poly 3D game asset of a cartoon-style robot with moss-green plating, rounded limbs with organic curves, and joint segments resembling carved stone. The body surface includes etched vine-like patterns and muted earth-tone highlights.",
    "Low-poly 3D game asset of a stylized sword with sun-bleached bronze blade, angular geometric hilt, and sandstone-colored grip. The blade edges are subtly faceted, evoking the texture of dry rock formations."
]

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

@retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(6))
def completion_with_backoff(**kwargs):
    return client.chat.completions.create(**kwargs)

def enhance_flux_prompt(prompt, model="gpt-4o"):
    """
    Enhance a flux text prompt using OpenAI's ChatGPT API.

    Args:
        prompt (str): The original flux text prompt.
        api_key (str): Your OpenAI API key.
        model (str): The OpenAI model to use.

    Returns:
        str: The enhanced prompt.
    """

    system_message = {
        "role": "system",
        "content": SYS_PROMPT
    }

    user_message = {
        "role": "user",
        "content": prompt
    }

    try:
        response = completion_with_backoff(
            model=model,
            messages=[system_message, user_message],
            # max_tokens=1024,
            # temperature=0.7,
            # n=1
        )

        enhanced_prompt = response.choices[0].message.content.strip()
        # print(f"Enhanced Prompt: {enhanced_prompt}")
        return enhanced_prompt
    except Exception as e:
        print(f"Error enhancing prompt: {e}")
        raise e
        # return prompt

if __name__ == "__main__":
    # Example usage
    # import os
    # openai.api_key = os.getenv("OPENAI_API_KEY")  # Set your OpenAI API key here

    original_prompt = "(powerful antlered forest guardian warrior:1.3), male humanoid, massive muscular build, grey‑blue skin etched with tribal tattoos, long flowing red hair, enormous moose‑like antlers adorned with skull talismans and hanging charms, wearing primitive leather loincloth, rope and chain belts with bone trophies, scars and faint glowing runes, standing in a neutral T‑pose on a tiled studio floor, photorealistic, high detail, 4k, cinematic lighting, Unreal Engine style, octane render"
    llm_res = enhance_flux_prompt(original_prompt)
    res = json.loads(llm_res)
    print(f"Original Prompt: {original_prompt}")
    print(f"Main Prompt: {res['main_prompt']}")
    print(f"Texture Prompt: {res['texture_prompt']}")
# Example usage:
# api_key = "your-openai-api-key"
# prompt = "A futuristic city skyline at sunset"
# print(enhance_flux_prompt(prompt, api_key))