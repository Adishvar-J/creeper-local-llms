from fastapi import FastAPI, UploadFile, HTTPException
import json
import os
# import whisper
from typing import Any, Optional
from abc import ABC, abstractmethod

app = FastAPI()

# registry loading
with open("registry.json", "r") as f:
    registry = json.load(f)

class BaseModelHandler(ABC):
    @abstractmethod
    def load(self, config: dict):
        pass

    @abstractmethod
    def infer(self, input_data):
        pass

    @abstractmethod
    def unload(self):
        pass

class WhisperHandler(BaseModelHandler):
    def __init__(self):
        self.model = None

    def load(self, config: dict):
        import whisper
        self.model = whisper.load_model(config['model-id'],download_root=config['model-path'])
        #print(f"model loaded: {self.model}")
    
    def infer(self, input_data):
        result = self.model.transcribe(input_data) # type: ignore
        return {
            "text": result['text']
        }
    def unload(self):
        self.model = None
        import gc
        gc.collect()

class TransformersHandler(BaseModelHandler):
    def __init__(self):
        self.model = None

    def load(self, config: dict):
        from transformers import pipeline
        self.model = pipeline(
            config["task"],
            model=config["model-path"],
            local_files_only=True
        )

    def infer(self, input_data):
        result = self.model(input_data) # type: ignore
        return {"result": result}
    
    def unload(self):
        import gc
        gc.collect()

HANDLERS = {
    "openai-whisper": WhisperHandler,
    "transformers": TransformersHandler
}

# model state
class  ModelState:
    def __init__(self):
        self.name: Optional[str] = None
        self.instance: Optional[BaseModelHandler] = None
current_model = ModelState()


# def load_model_instance(model_name):
#     config = registry['models'].get(model_name)
#     if not config:
#         raise ValueError(f"Model {model_name} not in registry")
#     # if config["loader"] =="openai-whisper":
#     #     import whisper
#     model = whisper.load_model(config['model-id'], download_root=config['model-path'])
#     return model
    


# def unload_current_model():
#     current_model.name = None
#     current_model.instance = None
#     import gc
#     gc.collect()




# end points

@app.get("/models")
async def get_models():
    return {
        "available": list(registry['models'].keys()),
        "loaded": current_model.name
    }

@app.get("/status")
async def get_status():
    return {
        "loaded": current_model.name is not None,
        "model": current_model.name,
        "instance": current_model.instance is not None
    }


@app.post("/load")
async def load(model_name: str):
    if current_model.name == model_name:
        return {"message": f"{model_name} already loaded"}
    
    if current_model.instance is not None:
        current_model.instance.unload()
    config = registry['models'].get(model_name)
    #print(config)
    if not config:
        raise HTTPException(status_code=404, detail="Model not in registry") 
    loader_type = config['loader']
    if loader_type not in HANDLERS:
        raise  HTTPException(status_code=400, detail=f"Unknown loader: {loader_type}")
    handler = HANDLERS[loader_type]()
    handler.load(config)
    try:
        print(f"Loading {model_name}...")
        current_model.instance = handler
        current_model.name = model_name
        return {
            "message": f"{model_name} loaded  successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    

@app.post("/unload")
async def unload_model():
    if current_model.name == None:
        return {"message": "No model is loaded."}
    if current_model.instance is not None:
        print(f"Unloading model: {current_model.name}")
        current_model.instance.unload()
        current_model.instance = None
        current_model.name = None
        print("Unloaded successfully.")
        return {"message": "Model unloaded"}



@app.post("/infer")
async def infer(file: UploadFile = None, text: str = None): # type: ignore
    if current_model.instance is None:
        raise HTTPException(status_code=400, detail="No model loaded")
    
    handler = current_model.instance

    if file:
        temp_path = f"temp_{file.filename}"
        with open(temp_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        try:
            result = handler.infer(temp_path) # type: ignore
            return result
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    elif text:
        return handler.infer(text)
    else:
        raise HTTPException(
            status_code=500,
            detail="Provide file or text input."
        )
    

###  