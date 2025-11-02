#This is an example that uses the websockets api and the SaveImageWebsocket node to get images directly without
#them being saved to disk

import websocket #NOTE: websocket-client (https://github.com/websocket-client/websocket-client)
import json
import urllib.request
import random
import uuid
# import utils

class ComfyUIClient:
  def __init__(self, server_address="localhost:8188"):
    self.server_address = server_address
    self.headers = {'user-agent': 'ComfyuiRequest luontv'}
    self.client_id = str(uuid.uuid4())
    self.seed = random.randint(1, 10000000000000000)
      
  def queue_prompt(self,prompt):
    p = {"prompt": prompt, "client_id": self.client_id, "headers": self.headers}
    # print(p)
    data = json.dumps(p).encode('utf-8')
    #print(self.headers)
    req =  urllib.request.Request("http://{}/prompt".format(self.server_address), data=data, headers=self.headers)
    rep = urllib.request.urlopen(req)
    #print(rep.headers)
    return json.loads(rep.read())

  def get_images(self, ws, prompt):
    prompt_req = self.queue_prompt(prompt)
    prompt_id = prompt_req['prompt_id']

    images_output = []
    current_node = ""
    while True:
        out = ws.recv()
        if isinstance(out, str):
            message = json.loads(out)
            if message['type'] == 'executing':
                data = message['data']
                if data['prompt_id'] == prompt_id:
                    if data['node'] is None:
                        break #Execution is done
                    else:
                        current_node = data['node']
            if current_node == 'output_node':
                data = message['data']
                # images_output = output_images.get(current_node, [])
                if 'output' in data:
                    images_output = data['output']['result']
                    # output_images[current_node] = images_output
    
    # list_info = output_images["output_node"][0]["images"]
    # images = []
    # for img_info in list_info:
    #     image_data = self.get_data(img_info["filename"], img_info["subfolder"], img_info["type"])
    #     images.append(
    #        utils.bytes_to_base64(image_data)
    #     )
    return images_output[0]
      
  def get_data(self, filename, subfolder, folder_type):
    data = {"filename": filename, "subfolder": subfolder, "type": folder_type}
    # print(data)
    url_values = urllib.parse.urlencode(data)
    with urllib.request.urlopen("http://{}/view?{}".format(self.server_address, url_values)) as response:
        return response.read()
  
  def queue(self, prompt):
    ws = websocket.WebSocket()
    ws.connect("ws://{}/ws?clientId={}".format(self.server_address, self.client_id))
    #print(ws.getheaders())
    if "x-server" in ws.headers:
        self.headers.update({"x-server":ws.headers["x-server"]})
    if "set-cookie" in ws.headers:
        self.headers.update({"cookie":ws.headers["set-cookie"]})
    images = self.get_images(ws, prompt)
    ws.close()
    return images
  
  def load_prompt(self, prompt='Mesh_Generation_API.json', prompt_dir='wf'):
    with open(f'assets/{prompt_dir}/{prompt}') as f:
        prompt = json.load(f)
    return prompt
    
  def gen_mesh(self, image, output_name, num_face, seed=-1):
    genmesh_prompt = self.load_prompt('Mesh_Generation_API.json')

    genmesh_prompt["14"]["inputs"]["image"] = image
    genmesh_prompt["10"]["inputs"]["seed"] = seed if seed != -1 else self.seed
    genmesh_prompt["20"]["inputs"]["filename_prefix"] = output_name
    genmesh_prompt["19"]["inputs"]["max_facenum"] = num_face

    return self.queue(genmesh_prompt)

  def gen_textured_mesh(self, image, output_name, texture_prompt, num_face, seed=-1):
    genmesh_prompt = self.load_prompt('Full_Workflow_Upscale_API.json')

    genmesh_prompt["14"]["inputs"]["image"] = image
    genmesh_prompt["37"]["inputs"]["seed"] = seed if seed != -1 else self.seed
    genmesh_prompt["62"]["inputs"]["value"] = seed if seed != -1 else self.seed
    genmesh_prompt["49"]["inputs"]["output_mesh_name"] = output_name
    genmesh_prompt["110"]["inputs"]["prompt_template"] = "{x}, (micro details:1.2), " + texture_prompt
    genmesh_prompt["30"]["inputs"]["value"] = num_face

    print(genmesh_prompt["110"]["inputs"]["prompt_template"])

    return self.queue(genmesh_prompt)
