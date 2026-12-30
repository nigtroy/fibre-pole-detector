# Streamlit-based Streetview fibre pole detection System
#### EXPLORE Data Science Academy Internship Project - TEAM 14
## 1) Overview

<img src="resources/samples/wooden-pole-clouds.jpg" alt="Wooden utility pole above trees against a blue sky" width="320">

Photo by [Tyler Hardie](https://unsplash.com/photos/wooden-utility-pole-against-a-blue-sky-with-clouds-UeB5GlpLrck) on Unsplash. See [CREDITS.md](CREDITS.md) for all sample photos.

This repository forms the code base that team 14 of EDSA of all the work we did to successfully complete our project on building a Streetview fibre pole detection algorithm.The model was further incorporated into a [Streamlit](https://www.streamlit.io/) web application framework. 

The project involved building an object detection model that could predict or detect the prescence of fibre poles in streetview images. The underlying main objective was that for any geographical location provided in the form of a polygon, our model should be able to run prediction on multiple images that have been randomly sampled from multiple [streetview](https://developers.google.com/maps/documentation/streetview/overview) coordinates within the area.  


#### 1.1) Object Detection
The object detection model that was used to achieve our results was the [efficientdet](https://doi.org/10.48550/arXiv.1911.09070) d0 object detection model. Stock images of streetview imagery with utility poles were retrieved from [istockphoto](https://www.istockphoto.com/). We prepared the data by annotating and splitting into our train, test and validation set using the [Roboflow](https://roboflow.com/) platform and [VIA](https://www.robots.ox.ac.uk/~vgg/software/via/) annotation tool. The model was further trained using the [Tensorflow Object Detection 2](https://tensorflow-object-detection-api-tutorial.readthedocs.io/en/latest/) api. 

[![Tensorflow Object detection api 2](/resources/imgs/tfod_efficientdet.jpg)](https://www.youtube.com/watch?v=yJg1FX2goCo)

#### 1.2) Onnx model
Though the tensforflow model was exported after training was done to be used for inference, the exported model was converted to an onnx model using the [tf2onnx](https://github.com/onnx/tensorflow-onnx) converter. Inference is run on images using the [onnxruntime](https://onnxruntime.ai/) api that connects to our onnx model and runs inference onn images passed to the model. 

#### 1.3) Description of contents

Below is a high-level description of the main contents within this repo:

| File Name                             | Description                                                       |
| :---------------------                | :--------------------                                             |
| `streamlit_app/streamlit_app.py`      | Base Streamlit application definition.                            |
| `streamlit_app/detector.py`           | Runs the ONNX model and draws detections.                         |
| `streamlit_app/streetview.py`         | Google Street View API client.                                    |
| `streamlit_app/extract_from_area.py`  | Python code with modules to help with sampling from area.         |
| `streamlit_app/map_builder.py`        | Python code with modules for communication with folium maps.      |
| `streamlit_app/pages/`                | Extra app pages, such as the results map.                         |
| `streamlit_app/models/`               | Directory for storring all onnx models .                          |
| `resources/imgs/  `                   | Folder to store images for readme.                                |
| `resources/samples/`                  | Sample images shown on the Image page.                            |


## 2) Usage Instructions
#### 2.1) Pre-requisites
Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then install the dependencies from the root of the repo:
```bash
uv sync
```

#### 2.2) Setting up the API key
The location, area and map options need a Google Street View Static API key, which you can create [here](https://developers.google.com/maps/documentation/streetview/get-api-key). Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your key in it. If no key is set, the app asks each visitor for their own.

Street View images are held in memory while they are checked and are not stored.

#### 2.3) Running the app
Run this from the root of the repo:
```bash
uv run streamlit run streamlit_app/streamlit_app.py
```
