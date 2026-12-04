# AgroMind -- Intelligent Agricultural Decision Support System

## Software Requirements Specification (SRS)

**Document type:** Project requirements and technical specification\
**Project name:** AgroMind\
**Version:** 1.0 -- Initial draft\
**Date:** 4 December 2026\
**Primary development environment:** Visual Studio Code\
**Target platform:** Responsive web application

------------------------------------------------------------------------

## 1. Project Overview

### 1.1 Project description

AgroMind is a web-based, AI-powered agricultural decision support system
designed to help farmers make informed decisions about crop production.
It integrates machine learning models, agricultural calculations, soil
information, weather data and crop requirements into one platform.

The system will provide:

1.  Crop disease detection from uploaded leaf images.
2.  Planting-period recommendations.
3.  Crop yield prediction.
4.  Irrigation recommendations.
5.  Soil and weather analysis.
6.  An integrated decision engine that combines outputs from the
    individual modules.

AgroMind is intended initially for a defined set of crops, with maize,
beans, tomatoes and potatoes proposed as the first supported crops. The
architecture should allow additional crops to be added as suitable
datasets and validated models become available.

### 1.2 Problem statement

Farmers often need to consult different sources or make decisions using
incomplete information about crop diseases, planting periods, soil
conditions, rainfall, irrigation and expected yields. Separate tools may
provide isolated results without showing how one farm condition affects
another.

AgroMind will address this problem by bringing several agricultural
analysis capabilities together in a single web application. It will use
available farm information, external datasets and trained predictive
models to generate understandable, coordinated recommendations.

### 1.3 Main goal

To design and implement an integrated agricultural intelligence platform
that uses machine learning, environmental data and agricultural decision
logic to support better farm planning and crop management.

### 1.4 Specific objectives

-   Develop a crop disease detection module using image classification.
-   Develop a planting-period recommendation module using crop calendars
    and weather information.
-   Develop a crop yield prediction model using crop, soil, weather and
    historical production data.
-   Develop an irrigation recommendation module using crop water
    requirements and environmental information.
-   Develop a soil and weather analysis module for evaluating crop
    suitability.
-   Integrate the modules through a central decision engine.
-   Develop a responsive web application for farmers to manage farms and
    access predictions.
-   Evaluate model performance, system reliability and the usefulness of
    integrated recommendations.

### 1.5 Target users

-   Smallholder farmers.
-   Commercial farmers.
-   Agricultural extension officers.
-   Agricultural researchers and students.
-   System administrators.

------------------------------------------------------------------------

## 2. Project Scope

### 2.1 In scope

-   User registration, login and profile management.
-   Farm registration and management.
-   Recording farm location, size, crops and soil measurements.
-   Retrieving relevant weather and soil information from supported data
    services.
-   Uploading crop images for disease classification.
-   Planting-period recommendations.
-   Crop yield estimation.
-   Irrigation requirement estimation and recommendations.
-   Soil and weather suitability analysis.
-   Integrated analysis across the modules.
-   Prediction history and report generation.
-   Model evaluation, version tracking and monitoring.
-   Responsive desktop and mobile-browser interface.

### 2.2 Out of scope for the initial release

-   Autonomous control of irrigation equipment.
-   Guaranteed disease diagnosis or treatment prescriptions.
-   Guaranteed crop yield or income forecasts.
-   Replacement of laboratory soil testing or professional agronomic
    advice.
-   Automatic operation of farm machinery.
-   Support for every crop, country and agroecological zone at launch.
-   Guaranteed real-time weather observations where the selected data
    provider does not supply them.

### 2.3 Initial crop scope

The proposed initial crop catalogue is:

-   Maize.
-   Beans.
-   Tomatoes.
-   Potatoes.

A crop should only be enabled for a particular model when adequate,
relevant and documented training or reference data are available.

------------------------------------------------------------------------

## 3. System Architecture

### 3.1 Architectural overview

AgroMind will use a modular, three-layer architecture:

1.  **Frontend:** React, TypeScript and Tailwind CSS. Provides the user
    interface and communicates with the backend through HTTPS REST APIs.
2.  **Backend:** Python and FastAPI. Handles authentication, validation,
    farm data, external data integration, model orchestration,
    agricultural calculations, recommendations and reporting.
3.  **Machine learning and data layer:** Trained model artefacts,
    preprocessing pipelines, PostgreSQL and external agricultural data
    sources.

Model training and experimentation will be performed in Google Colab to
reduce local hardware requirements. Trained models and their associated
preprocessing artefacts will then be exported and integrated into the
backend for inference.

### 3.2 Technology stack

  -----------------------------------------------------------------------
  Layer                   Technology              Purpose
  ----------------------- ----------------------- -----------------------
  IDE                     Visual Studio Code      Primary development
                                                  environment

  Frontend                React                   Web user interface

  Language                TypeScript              Frontend application
                                                  logic and types

  Build tool              Vite                    Frontend development
                                                  and build

  Styling                 Tailwind CSS and CSS    Responsive design

  Routing                 React Router            Frontend navigation

  API client              Axios or Fetch          Backend communication

  Charts                  Recharts                Agricultural data
                                                  visualisation

  Maps                    Leaflet / React Leaflet Farm location selection
                                                  and maps

  Backend                 FastAPI                 REST API

  Backend language        Python                  Business logic and ML
                                                  integration

  Validation              Pydantic                Request and response
                                                  validation

  Database                PostgreSQL              Persistent structured
                                                  data

  ORM                     SQLAlchemy              Database access

  Migrations              Alembic                 Database schema
                                                  versioning

  Tabular ML              Scikit-learn, XGBoost   Classification and
                                                  regression

  Deep learning           TensorFlow/Keras or     Image classification
                          PyTorch                 

  Image processing        Pillow and OpenCV       Image preparation

  Data processing         Pandas and NumPy        Data cleaning and
                                                  transformation

  Model storage           Joblib / Keras          Model artefacts
                          SavedModel              

  Training                Google Colab            Model experimentation
                                                  and training

  Testing                 Pytest, Vitest, React   Automated tests
                          Testing Library         

  Version control         Git and GitHub          Source control
  -----------------------------------------------------------------------

The project will use VS Code as its primary IDE. Android Studio is not
required.

------------------------------------------------------------------------

## 4. Functional Requirements

Requirements are assigned priorities:

-   **Must:** Essential for the initial usable system.
-   **Should:** Important, but can follow the core implementation.
-   **Could:** Optional enhancement.
-   **Research:** Requires investigation and experimental validation.

### 4.1 User accounts and access control

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-001                  The system shall allow  Must
                          a new farmer to         
                          register using the      
                          required account        
                          details.                

  FR-002                  The system shall allow  Must
                          registered users to log 
                          in and log out          
                          securely.               

  FR-003                  The system shall allow  Should
                          users to view and       
                          update their profile    
                          information.            

  FR-004                  The system shall        Must
                          restrict farm records   
                          and predictions to      
                          their authorised        
                          owners.                 

  FR-005                  The system shall        Should
                          support an              
                          administrator role for  
                          system management.      

  FR-006                  The system shall        Should
                          provide password reset  
                          functionality through a 
                          secure process.         
  -----------------------------------------------------------------------

### 4.2 Farm management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-007                  The system shall allow  Must
                          a farmer to register    
                          one or more farms.      

  FR-008                  The system shall        Must
                          capture farm name,      
                          location and farm area. 

  FR-009                  The system shall allow  Should
                          a farmer to select a    
                          farm location using a   
                          map or enter            
                          coordinates.            

  FR-010                  The system shall allow  Must
                          farmers to update or    
                          archive farm records.   

  FR-011                  The system shall allow  Must
                          farmers to record soil  
                          measurements and their  
                          measurement dates.      

  FR-012                  The system shall allow  Must
                          farmers to register     
                          crops grown on each     
                          farm.                   

  FR-013                  The system shall record Should
                          crop planting dates and 
                          growth stages where     
                          supplied.               

  FR-014                  The system shall        Must
                          distinguish             
                          user-entered,           
                          laboratory-measured and 
                          externally estimated    
                          data.                   
  -----------------------------------------------------------------------

### 4.3 Crop disease detection

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-015                  The system shall allow  Must
                          a user to upload a crop 
                          leaf image.             

  FR-016                  The system shall        Must
                          validate the uploaded   
                          file type and size.     

  FR-017                  The system shall allow  Should
                          the user to select the  
                          crop type when          
                          necessary.              

  FR-018                  The system shall        Must
                          preprocess the image to 
                          match the disease       
                          model's input           
                          requirements.           

  FR-019                  The system shall        Must
                          classify the image into 
                          a supported healthy or  
                          disease category.       

  FR-020                  The system shall        Must
                          display the predicted   
                          class and model         
                          confidence or an        
                          appropriate uncertainty 
                          indicator.              

  FR-021                  The system shall        Should
                          provide general         
                          informational guidance  
                          associated with the     
                          predicted class.        

  FR-022                  The system shall        Must
                          communicate when an     
                          image is unclear or     
                          outside supported model 
                          classes.                

  FR-023                  The system shall store  Should
                          the prediction, date,   
                          model version and       
                          permitted image         
                          reference.              

  FR-024                  The system should allow Should
                          a farmer to view        
                          previous disease        
                          predictions.            
  -----------------------------------------------------------------------

Disease results must be presented as AI-assisted predictions, not
definitive diagnoses. The application should encourage confirmation by a
qualified agricultural professional when the result is uncertain or
consequential.

### 4.4 Planting-period recommendation

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-025                  The system shall accept Must
                          a farm, crop and        
                          intended planting       
                          context.                

  FR-026                  The system shall        Must
                          retrieve or use         
                          relevant historical and 
                          forecast weather data   
                          when available.         

  FR-027                  The system shall use    Must
                          crop-calendar or        
                          agronomic reference     
                          information where       
                          available.              

  FR-028                  The system shall        Must
                          estimate or rank        
                          suitable planting       
                          windows for the         
                          selected crop and       
                          location.               

  FR-029                  The system shall        Should
                          explain the major       
                          factors affecting the   
                          recommendation.         

  FR-030                  The system shall        Must
                          identify missing or     
                          stale data that may     
                          reduce recommendation   
                          reliability.            

  FR-031                  The system should show  Could
                          alternative planting    
                          windows where supported 
                          by the data.            
  -----------------------------------------------------------------------

### 4.5 Crop yield prediction

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-032                  The system shall accept Must
                          crop, farm area, soil   
                          and relevant weather    
                          features.               

  FR-033                  The system shall        Must
                          validate input values   
                          and units before        
                          prediction.             

  FR-034                  The system shall        Must
                          estimate crop yield     
                          using the selected      
                          trained model.          

  FR-035                  The system shall        Must
                          display yield in a      
                          clearly identified      
                          unit, such as tonnes    
                          per hectare.            

  FR-036                  The system shall        Must
                          calculate estimated     
                          total production when   
                          farm area is available  
                          and the model output    
                          supports it.            

  FR-037                  The system should       Should
                          display a prediction    
                          range or uncertainty    
                          estimate where          
                          validated.              

  FR-038                  The system should       Should
                          explain important       
                          factors influencing the 
                          prediction.             

  FR-039                  The system shall store  Should
                          yield predictions with  
                          model version and input 
                          context.                
  -----------------------------------------------------------------------

### 4.6 Irrigation recommendation

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-040                  The system shall accept Must
                          crop type and growth    
                          stage where available.  

  FR-041                  The system shall use    Must
                          relevant weather,       
                          rainfall and soil       
                          information.            

  FR-042                  The system shall        Must
                          estimate crop water     
                          requirements using a    
                          documented              
                          water-balance or        
                          evapotranspiration      
                          method where            
                          applicable.             

  FR-043                  The system shall        Must
                          estimate water deficit  
                          or surplus based on     
                          available inputs.       

  FR-044                  The system shall        Must
                          recommend an irrigation 
                          amount or indicate when 
                          irrigation may be       
                          required.               

  FR-045                  The system shall        Must
                          clearly state the units 
                          and time period         
                          associated with water   
                          recommendations.        

  FR-046                  The system shall        Must
                          identify when required  
                          inputs are unavailable  
                          or too uncertain.       

  FR-047                  The system should       Should
                          explain the factors     
                          influencing an          
                          irrigation              
                          recommendation.         
  -----------------------------------------------------------------------

### 4.7 Soil and weather analysis

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-048                  The system shall accept Must
                          soil properties such as 
                          pH, nitrogen,           
                          phosphorus, potassium   
                          and texture where       
                          available.              

  FR-049                  The system shall        Should
                          retrieve location-based 
                          soil estimates from a   
                          supported source where  
                          available.              

  FR-050                  The system shall        Must
                          retrieve relevant       
                          weather observations or 
                          forecasts from a        
                          supported source.       

  FR-051                  The system shall        Must
                          display the source and  
                          retrieval date of       
                          external data.          

  FR-052                  The system shall assess Must
                          soil and weather        
                          suitability for a       
                          selected crop using     
                          documented criteria or  
                          a validated model.      

  FR-053                  The system shall        Should
                          identify potential soil 
                          or environmental        
                          limitations.            

  FR-054                  The system shall        Must
                          distinguish measured    
                          values from modelled or 
                          remotely estimated      
                          values.                 
  -----------------------------------------------------------------------

### 4.8 Integrated decision engine

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-055                  The system shall        Must
                          provide an integrated   
                          analysis for a selected 
                          farm and crop.          

  FR-056                  The decision engine     Must
                          shall obtain outputs    
                          from relevant           
                          individual modules.     

  FR-057                  The decision engine     Must
                          shall consider missing, 
                          stale or low-confidence 
                          inputs.                 

  FR-058                  The system shall        Must
                          combine relevant soil,  
                          weather, planting,      
                          yield and water         
                          information using       
                          documented logic.       

  FR-059                  The system shall        Must
                          display individual      
                          component results as    
                          well as any combined    
                          score.                  

  FR-060                  The system shall        Must
                          explain the main        
                          factors behind its      
                          integrated              
                          recommendation.         

  FR-061                  The system shall        Must
                          identify conflicting    
                          model outputs instead   
                          of silently hiding      
                          them.                   

  FR-062                  The system should allow Should
                          users to compare        
                          supported crop options  
                          for a farm.             

  FR-063                  The system should store Should
                          integrated reports and  
                          the model versions      
                          used.                   
  -----------------------------------------------------------------------

### 4.9 Reports and history

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-064                  The system shall        Must
                          display a history of    
                          predictions for an      
                          authorised user.        

  FR-065                  The system shall allow  Should
                          users to filter         
                          historical results by   
                          farm, crop, module and  
                          date.                   

  FR-066                  The system should       Should
                          generate a downloadable 
                          farm analysis report.   

  FR-067                  The system should       Should
                          display charts for      
                          relevant historical     
                          weather and prediction  
                          data.                   
  -----------------------------------------------------------------------

### 4.10 Administration and model management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  FR-068                  The system should allow Should
                          authorised              
                          administrators to       
                          manage supported crop   
                          information.            

  FR-069                  The system shall record Must
                          model names and         
                          versions used for       
                          predictions.            

  FR-070                  The system should       Should
                          provide model health    
                          and service error       
                          information to          
                          administrators.         

  FR-071                  The system shall        Must
                          prevent untrusted model 
                          files from being        
                          loaded.                 
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 5. Non-Functional Requirements

### 5.1 Performance

-   NFR-001: Standard API requests should respond within an agreed
    target under normal test conditions.
-   NFR-002: Image inference should complete within a practical time on
    the deployment hardware.
-   NFR-003: Large or slow operations should provide clear loading
    states to the user.
-   NFR-004: Model loading should be managed efficiently; models should
    not be reloaded unnecessarily for every request.
-   NFR-005: External API delays should not cause the entire application
    to fail without a clear error response.

### 5.2 Reliability and availability

-   NFR-006: The system shall validate inputs before invoking models.
-   NFR-007: The system shall handle unavailable external services
    gracefully.
-   NFR-008: The system shall not fabricate predictions when required
    data or model artefacts are unavailable.
-   NFR-009: The database shall be backed up according to the deployment
    plan.
-   NFR-010: Errors shall be logged without exposing passwords, tokens
    or sensitive information.

### 5.3 Usability and accessibility

-   NFR-011: The interface shall be responsive on desktop, tablet and
    mobile browsers.
-   NFR-012: Forms shall use clear labels, validation messages and
    units.
-   NFR-013: Charts shall include readable labels and explanatory text.
-   NFR-014: Important results shall not rely on colour alone to
    communicate status.
-   NFR-015: The application should use clear, farmer-friendly language
    and explain technical terms.

### 5.4 Security and privacy

-   NFR-016: Passwords shall be stored using a suitable password hashing
    algorithm.
-   NFR-017: Protected endpoints shall require authentication.
-   NFR-018: Users shall only access records they are authorised to
    view.
-   NFR-019: Secrets and API keys shall be stored in environment
    variables or a secrets manager.
-   NFR-020: Uploaded files shall be validated and stored securely.
-   NFR-021: Data collection and image retention shall follow a
    documented privacy policy and consent process.
-   NFR-022: Network communication in production shall use HTTPS.

### 5.5 Maintainability and scalability

-   NFR-023: Frontend, backend, model services and training notebooks
    shall be organised into separate modules.
-   NFR-024: Each predictive model shall be independently replaceable or
    updateable.
-   NFR-025: API request and response structures shall be documented.
-   NFR-026: Database changes shall be managed through migrations.
-   NFR-027: The system shall support adding crops and model versions
    without redesigning the entire application.

### 5.6 Data quality and transparency

-   NFR-028: Data sources, licences, retrieval dates and transformations
    shall be documented.
-   NFR-029: Units and coordinate systems shall be standardised.
-   NFR-030: The system shall identify whether data is measured,
    user-entered, observed, forecast or estimated.
-   NFR-031: Prediction outputs shall include the model version and
    relevant limitations.
-   NFR-032: Model evaluation shall use data splits that reduce temporal
    and geographical leakage.

------------------------------------------------------------------------

## 6. Machine Learning and Agricultural Intelligence Requirements

### 6.1 Disease detection model

**Task:** Image classification.

**Candidate models:** - MobileNetV2. - EfficientNet. - Other suitable
lightweight convolutional neural networks.

**Initial dataset:** PlantVillage.

**Additional validation:** Field images from relevant crops and growing
environments, including Kenyan conditions where ethically and
practically obtainable.

**Input:** Leaf image, and optionally crop type.

**Output:** - Predicted disease or healthy class. - Class confidence or
calibrated uncertainty. - Model version. - General informational
guidance.

**Evaluation:** - Accuracy. - Precision. - Recall. - Macro and weighted
F1-score. - Confusion matrix. - External field-image evaluation.

A model trained on controlled images must not be assumed to generalise
to real farm images without testing.

### 6.2 Planting-period model

**Task:** Classification, ranking or recommendation of planting windows.

**Potential methods:** - Agronomic rule-based baseline. - Random
Forest. - XGBoost. - Ranking or scoring model.

**Potential inputs:** - Crop. - Farm location. - Historical rainfall. -
Forecast rainfall where available. - Temperature. - Crop calendar. -
Agroecological zone. - Crop-specific growing requirements.

**Output:** - Recommended planting window. - Alternative windows where
supported. - Suitability or confidence indicator. - Explanation of
relevant conditions.

### 6.3 Yield prediction model

**Task:** Regression.

**Candidate algorithms:** - Random Forest Regressor. - XGBoost
Regressor. - LightGBM, where suitable.

**Potential inputs:** - Crop type. - Farm area. - Soil properties. -
Rainfall. - Temperature. - Growing season. - Historical crop
production. - Other validated agronomic variables.

**Output:** - Estimated yield per unit area. - Estimated total
production where farm area is known. - Uncertainty or prediction
interval where validated.

**Evaluation:** - Mean Absolute Error (MAE). - Root Mean Squared Error
(RMSE). - R-squared. - Error analysis by crop, location and season.

### 6.4 Irrigation recommendation

The irrigation module should use an agronomically grounded water-balance
approach rather than relying exclusively on a generic classification
model.

Potential methods and inputs: - Reference evapotranspiration (ET0). -
Crop coefficient (Kc). - Crop growth stage. - Effective rainfall. - Soil
water characteristics. - Irrigation efficiency where known. - Available
soil moisture measurements or estimates.

A simplified crop evapotranspiration relationship is:

`ETc = Kc × ET0`

The method, assumptions, units and time period must be documented.
Machine learning may be used to estimate uncertain inputs or improve
predictions when suitable training data exists.

**Output:** - Estimated crop water requirement. - Estimated water
deficit. - Suggested irrigation timing or amount. - Explanation and
limitations.

### 6.5 Soil and weather suitability model

**Potential inputs:** - Soil pH. - Nitrogen, phosphorus and potassium. -
Soil texture. - Organic carbon. - Rainfall. - Temperature. - Crop
requirements. - Agroecological information.

**Potential methods:** - Agronomic suitability rules. - Random Forest. -
XGBoost. - Hybrid scoring and classification.

**Output:** - Crop suitability category or score. - Limiting factors. -
Data completeness indicator. - Suggested areas for further measurement
or investigation.

------------------------------------------------------------------------

## 7. Integrated Agricultural Decision Engine

### 7.1 Purpose

The decision engine is the central innovation of AgroMind. It combines
outputs from individual modules to generate coordinated and explainable
agricultural recommendations.

### 7.2 Proposed Integrated Agricultural Suitability and Decision Score

A proposed score is:

`IASDS = ws*S + ww*W + wp*P + wy*Y + wr*R`

Where:

-   `S` = normalised soil suitability score.
-   `W` = normalised weather suitability score.
-   `P` = planting-window suitability score.
-   `Y` = normalised yield-potential score.
-   `R` = water-resource suitability score.
-   `ws`, `ww`, `wp`, `wy`, `wr` = documented weights.

All component scores must be placed on a common scale, such as 0--100,
before combination. Weights must be justified, documented and evaluated.
Missing component scores must not silently be treated as zero or as
favourable values.

### 7.3 Decision-engine requirements

-   DE-001: The engine shall receive validated outputs from relevant
    modules.
-   DE-002: The engine shall check data completeness and freshness.
-   DE-003: The engine shall preserve the original individual module
    outputs.
-   DE-004: The engine shall normalise component scores before combining
    them.
-   DE-005: The engine shall document its weights, thresholds and rules.
-   DE-006: The engine shall identify conflicting recommendations.
-   DE-007: The engine shall explain which factors influenced the final
    result.
-   DE-008: The engine shall communicate uncertainty and limitations.
-   DE-009: The engine shall record the algorithm and model versions
    used.
-   DE-010: The engine shall be evaluated against a baseline that
    presents separate module results without integrated prioritisation.

### 7.4 Explainability

The system should answer questions such as: - Why was this planting
window recommended? - Which soil properties reduced suitability? - Which
weather variables influenced the yield estimate? - Why might irrigation
be required? - Which information is missing? - How reliable is the
integrated result?

The combined score must not hide important constraints or be presented
as a guarantee of agricultural success.

------------------------------------------------------------------------

## 8. Dataset and External Data Requirements

No single dataset is expected to cover every AgroMind module. Multiple
sources will be combined carefully.

### 8.1 Proposed datasets and sources

  -----------------------------------------------------------------------
  Module                  Dataset / source        Intended use
  ----------------------- ----------------------- -----------------------
  Disease                 PlantVillage            Initial crop leaf image
                                                  classification

  Disease                 Field-image collections External validation
                                                  under real conditions

  Weather                 NASA POWER              Historical and other
                                                  supported
                                                  meteorological data

  Soil                    ISRIC SoilGrids         Location-based soil
                                                  property estimates

  Water                   FAO WaPOR               Evapotranspiration,
                                                  precipitation and water
                                                  productivity indicators

  Planting                FAO Crop Calendar       Crop planting and
                                                  growing-period
                                                  references

  Planting                World Bank Crop         Downloadable
                          Calendar for Africa     crop-calendar
                                                  information

  Yield                   Kenya National Bureau   Kenyan agricultural
                          of Statistics (KNBS)    production statistics

  Suitability             FAO/IIASA GAEZ          Crop suitability and
                                                  agroecological
                                                  information
  -----------------------------------------------------------------------

### 8.2 Source links

-   PlantVillage on Hugging Face: https://huggingface.co/datasets
-   PlantVillage GitHub:
    https://github.com/spMohanty/PlantVillage-Dataset
-   NASA POWER: https://power.larc.nasa.gov/
-   ISRIC SoilGrids: https://www.isric.org/explore/soilgrids
-   FAO WaPOR:
    https://www.fao.org/in-action/remote-sensing-for-water-productivity/wapor/en
-   FAO Crop Calendar:
    https://www.fao.org/giews/earthobservation/cropcalendar/
-   World Bank Data: https://data.worldbank.org/
-   KNBS: https://www.knbs.or.ke/
-   GAEZ: https://gaez.fao.org/

These links are starting points. Before using a particular file or API,
verify the exact dataset version, access method, licence, coverage,
variable definitions and terms of use.

### 8.3 Data preparation requirements

-   Document the original source of every dataset.
-   Record retrieval date and version where available.
-   Inspect missing values, duplicates and outliers.
-   Standardise units and date formats.
-   Align location identifiers and coordinate systems.
-   Avoid joining records that do not represent compatible locations,
    periods or crops.
-   Keep training, validation and test data separate.
-   Use chronological splits for time-dependent prediction.
-   Use location-based holdouts where possible to test geographical
    generalisation.
-   Prevent data leakage during preprocessing and feature engineering.
-   Document all transformations so inference uses the same
    preprocessing as training.

### 8.4 Data limitations

-   SoilGrids values are spatial estimates and are not equivalent to
    laboratory measurements.
-   Weather forecasts are not the same as historical observations.
-   Crop calendars may be broad and may not represent every local farm.
-   National or county-level yield statistics may not represent
    individual farms.
-   Controlled-environment disease images may not represent field
    conditions.
-   Different datasets may use different spatial resolutions, time
    periods and measurement definitions.

The system must communicate these limitations.

------------------------------------------------------------------------

## 9. Google Colab Training Requirements

### 9.1 Training environment

Google Colab will be used for model development because local computing
resources are limited.

### 9.2 Proposed notebook structure

``` text
AgroMind-ML/
├── 01_disease_detection.ipynb
├── 02_planting_recommendation.ipynb
├── 03_crop_yield_prediction.ipynb
├── 04_irrigation_recommendation.ipynb
├── 05_soil_weather_suitability.ipynb
├── 06_data_preprocessing.ipynb
├── 07_model_comparison.ipynb
└── 08_integrated_decision_engine.ipynb
```

### 9.3 Required notebook workflow

Each notebook shall: 1. Load the documented dataset. 2. Explore data
structure and quality. 3. Perform preprocessing. 4. Define leakage-aware
training, validation and test splits. 5. Train a baseline model. 6.
Train and tune candidate models where practical. 7. Evaluate using
suitable metrics. 8. Record experiments and parameters. 9. Save the
selected model. 10. Save preprocessing artefacts, feature definitions,
class mappings and model metadata. 11. Test that the saved artefacts can
be loaded and used for inference.

### 9.4 Model artefact structure

``` text
backend/
└── model_artifacts/
    ├── disease/
    │   ├── disease_model.keras
    │   ├── class_names.json
    │   └── metadata.json
    ├── planting/
    │   ├── planting_model.joblib
    │   ├── preprocessor.joblib
    │   └── metadata.json
    ├── yield/
    │   ├── yield_model.joblib
    │   ├── preprocessor.joblib
    │   └── metadata.json
    ├── irrigation/
    │   ├── model_or_parameters
    │   └── metadata.json
    └── suitability/
        ├── suitability_model.joblib
        ├── preprocessor.joblib
        └── metadata.json
```

Every model artefact must have a documented version, expected input
schema, preprocessing requirements, training dataset reference and
evaluation results.

------------------------------------------------------------------------

## 10. Backend Requirements -- FastAPI

### 10.1 Backend responsibilities

-   Authentication and authorisation.
-   Farm and crop management.
-   Input validation.
-   Database access.
-   Weather and soil data integration.
-   Model loading and inference.
-   Agricultural calculations.
-   Decision-engine orchestration.
-   Prediction history.
-   Reporting.
-   Logging and error handling.

### 10.2 Proposed API endpoints

All endpoints should be versioned under `/api/v1`.

  Method   Endpoint                  Purpose
  -------- ------------------------- -----------------------------------
  POST     `/auth/register`          Register a user
  POST     `/auth/login`             Authenticate a user
  GET      `/users/me`               Retrieve current profile
  POST     `/farms`                  Create a farm
  GET      `/farms`                  List authorised farms
  GET      `/farms/{farm_id}`        Retrieve farm details
  PUT      `/farms/{farm_id}`        Update farm details
  POST     `/disease/predict`        Predict disease from an image
  POST     `/planting/recommend`     Recommend planting period
  POST     `/yield/predict`          Predict crop yield
  POST     `/irrigation/recommend`   Recommend irrigation
  POST     `/soil/analyse`           Analyse soil information
  POST     `/suitability/evaluate`   Evaluate crop suitability
  POST     `/decision/analyse`       Run integrated analysis
  GET      `/weather/{farm_id}`      Retrieve farm weather information
  GET      `/predictions/history`    Retrieve prediction history
  GET      `/reports/{farm_id}`      Generate farm report
  GET      `/health`                 Check service health

### 10.3 Backend implementation requirements

-   Use Pydantic schemas for request and response validation.
-   Separate API routes from business logic.
-   Use SQLAlchemy for database access.
-   Use Alembic for schema migrations.
-   Load model artefacts through a model manager at application startup
    or through a controlled lazy-loading strategy.
-   Keep preprocessing consistent with training.
-   Handle missing model files and unavailable external services safely.
-   Apply authentication and ownership checks to protected resources.
-   Document APIs using FastAPI's OpenAPI documentation.
-   Include automated tests for routes, services and model interfaces.

------------------------------------------------------------------------

## 11. Database Requirements

PostgreSQL is the proposed relational database. PostGIS may be
introduced if advanced spatial queries become necessary.

### 11.1 Proposed database entities

  -----------------------------------------------------------------------
  Table                               Main fields
  ----------------------------------- -----------------------------------
  users                               id, name, email, password_hash,
                                      role, created_at

  farms                               id, user_id, farm_name, latitude,
                                      longitude, area_hectares

  soil_records                        id, farm_id, ph, nitrogen,
                                      phosphorus, potassium, texture,
                                      source_type, recorded_at

  weather_records                     id, farm_id, rainfall, temperature,
                                      humidity, source, observed_at

  crops                               id, crop_name, scientific_name,
                                      category

  farm_crops                          id, farm_id, crop_id,
                                      planting_date, growth_stage

  disease_predictions                 id, farm_id, crop_id,
                                      predicted_class, confidence,
                                      image_reference, model_version,
                                      created_at

  yield_predictions                   id, farm_id, crop_id,
                                      predicted_yield, unit,
                                      model_version, created_at

  planting_recommendations            id, farm_id, crop_id,
                                      recommended_start, recommended_end,
                                      suitability, model_version

  irrigation_recommendations          id, farm_id, crop_id, water_amount,
                                      unit, recommended_period,
                                      method_version

  suitability_results                 id, farm_id, crop_id, score,
                                      explanation, model_version

  decision_reports                    id, farm_id, crop_id,
                                      overall_score, recommendation,
                                      algorithm_version, created_at

  model_versions                      id, model_name, version, metrics,
                                      artefact_reference, created_at
  -----------------------------------------------------------------------

### 11.2 Database rules

-   A user may own multiple farms.
-   A farm may have multiple soil and weather records.
-   A farm may grow multiple crops over time.
-   Predictions should be linked to the relevant farm and crop where
    applicable.
-   Prediction records should preserve model or algorithm versions.
-   Passwords must never be stored in plain text.
-   Large images should be stored in controlled file or object storage,
    with references stored in the database.
-   Data source and measurement provenance should be preserved.

------------------------------------------------------------------------

## 12. Frontend Requirements -- React, TypeScript and Tailwind CSS

### 12.1 Required pages

1.  Login and registration.
2.  Farmer dashboard.
3.  Farm list and farm details.
4.  Add and edit farm.
5.  Crop disease detection.
6.  Planting advisor.
7.  Crop yield predictor.
8.  Irrigation advisor.
9.  Soil and weather analysis.
10. AgroMind Intelligence Centre.
11. Reports and prediction history.
12. User profile and settings.
13. Administrative pages, if included in the release.

### 12.2 Dashboard content

The dashboard should display: - Welcome message and user information. -
Registered farm count. - Current or latest available weather summary. -
Active crops. - Recent predictions. - Alerts about missing or stale
information. - Shortcuts to the five analysis modules. - Recent
integrated farm reports.

### 12.3 User experience requirements

-   Responsive layouts for mobile, tablet and desktop.
-   Clear navigation and page titles.
-   Consistent form validation.
-   Loading indicators during API and model operations.
-   Useful empty states when no farms or predictions exist.
-   Friendly error messages.
-   Charts with labels, units and explanatory text.
-   Accessible contrast and keyboard navigation.
-   Explanations alongside technical scores.
-   No reliance on colour alone to communicate status.

### 12.4 Suggested navigation

``` text
AgroMind
├── Dashboard
├── My Farms
│   ├── Add Farm
│   └── Farm Details
├── Crop Disease
├── Planting Advisor
├── Yield Predictor
├── Irrigation Advisor
├── Soil & Weather
├── Intelligence Centre
├── Reports & History
└── Settings
```

------------------------------------------------------------------------

## 13. Security, Privacy and Data Governance

-   Use a secure password hashing algorithm.
-   Protect private API routes with authentication.
-   Enforce record ownership in backend queries.
-   Validate uploaded image type, size and content.
-   Store secrets outside source code.
-   Use HTTPS in production.
-   Restrict CORS to approved frontend origins in production.
-   Avoid logging passwords, tokens or sensitive personal data.
-   Define retention rules for uploaded images and farm records.
-   Obtain appropriate consent before using user-submitted images or
    farm data for model training.
-   Document dataset licences and permitted use.
-   Load only trusted model artefacts.
-   Maintain database backups and a recovery procedure.

------------------------------------------------------------------------

## 14. Testing and Evaluation

### 14.1 Machine learning evaluation

  -----------------------------------------------------------------------
  Module                              Metrics
  ----------------------------------- -----------------------------------
  Disease detection                   Accuracy, precision, recall, macro
                                      F1, confusion matrix

  Planting recommendation             Macro F1, top-k accuracy or
                                      agreement with reference calendars

  Yield prediction                    MAE, RMSE, R-squared

  Irrigation                          Water requirement MAE/RMSE and
                                      comparison with reference
                                      calculations

  Soil suitability                    Precision, recall, F1, calibration
                                      and expert/reference agreement
  -----------------------------------------------------------------------

Metrics must be selected to match each model's task. The project must
report actual measured results, not assumed performance.

### 14.2 Software testing

-   Unit testing for business logic and preprocessing.
-   API testing for FastAPI routes.
-   Integration testing between frontend and backend.
-   Database testing for persistence and access control.
-   Security testing for authentication and ownership restrictions.
-   Validation testing for malformed inputs and unsupported images.
-   Performance testing for API and inference response times.
-   Error testing for unavailable external services and missing models.

### 14.3 Research evaluation

Suggested research questions:

1.  Does combining soil, weather and crop information improve the
    usefulness of agricultural recommendations?
2.  Can a multi-model decision engine provide more useful
    recommendations than isolated model outputs?
3.  How does missing or uncertain data affect recommendation
    reliability?
4.  How well do models trained on general datasets perform in Kenyan
    agricultural contexts?

Suggested comparison: - **Baseline:** Individual model outputs presented
separately. - **Proposed approach:** Integrated decision engine with
documented scoring, rules and explanations.

Evaluation should involve suitable reference data and, where feasible,
agricultural expert or user assessment. The project must not claim
improved accuracy or usefulness without evidence.

------------------------------------------------------------------------

## 15. Suggested Development Phases

### Phase 1 -- Application foundation

-   Create Git repository and project structure.
-   Set up React, TypeScript, Vite and Tailwind CSS.
-   Set up FastAPI.
-   Configure PostgreSQL and migrations.
-   Implement registration and login.
-   Implement farm management.
-   Create the initial dashboard.

**Deliverable:** Working web application with user accounts and farm
records.

### Phase 2 -- Dataset acquisition and preparation

-   Acquire datasets for each module.
-   Review licences and source documentation.
-   Explore and clean datasets in Colab.
-   Define model features and labels.
-   Create leakage-aware training and testing splits.

**Deliverable:** Documented datasets and reproducible preprocessing.

### Phase 3 -- Initial model development

-   Train the disease detection model.
-   Train the yield prediction model.
-   Compare candidate algorithms.
-   Evaluate and export model artefacts.

**Deliverable:** Evaluated disease and yield models.

### Phase 4 -- Remaining agricultural modules

-   Develop planting recommendation.
-   Develop irrigation calculations and any supporting model.
-   Develop soil-weather suitability.
-   Evaluate each module.

**Deliverable:** Five operational agricultural intelligence modules.

### Phase 5 -- Backend integration

-   Integrate model artefacts into FastAPI.
-   Implement external data services.
-   Implement model orchestration.
-   Implement integrated decision engine.
-   Store prediction history and model versions.

**Deliverable:** Integrated agricultural intelligence backend.

### Phase 6 -- Frontend integration

-   Build prediction forms and result views.
-   Connect frontend to API endpoints.
-   Implement charts and farm maps.
-   Build Intelligence Centre.
-   Implement reports and history.

**Deliverable:** Complete user-facing web application.

### Phase 7 -- Testing and deployment

-   Test model and software performance.
-   Conduct security and usability tests.
-   Evaluate integrated recommendations.
-   Prepare deployment configuration.
-   Complete technical documentation.

**Deliverable:** Tested, documented and deployable AgroMind system.

------------------------------------------------------------------------

## 16. Proposed Project Directory Structure

``` text
AgroMind/
├── frontend/
│   ├── public/
│   └── src/
│       ├── assets/
│       ├── components/
│       │   ├── common/
│       │   ├── charts/
│       │   ├── forms/
│       │   └── layout/
│       ├── pages/
│       │   ├── Dashboard/
│       │   ├── Farms/
│       │   ├── Disease/
│       │   ├── Planting/
│       │   ├── Yield/
│       │   ├── Irrigation/
│       │   ├── SoilWeather/
│       │   ├── Intelligence/
│       │   └── Reports/
│       ├── services/
│       ├── hooks/
│       ├── types/
│       ├── context/
│       ├── utils/
│       ├── App.tsx
│       └── main.tsx
│
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── ml/
│   │   └── main.py
│   ├── model_artifacts/
│   │   ├── disease/
│   │   ├── planting/
│   │   ├── yield/
│   │   ├── irrigation/
│   │   └── suitability/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── ml-training/
│   ├── notebooks/
│   ├── datasets/
│   ├── preprocessing/
│   ├── evaluation/
│   └── README.md
│
├── docs/
│   ├── requirements/
│   ├── architecture/
│   ├── diagrams/
│   ├── api/
│   └── research/
│
├── .gitignore
└── README.md
```

Large datasets, credentials, private images and secrets must not be
committed to the source repository.

------------------------------------------------------------------------

## 17. Risks and Mitigation

  -----------------------------------------------------------------------
  Risk                    Potential impact        Mitigation
  ----------------------- ----------------------- -----------------------
  Limited local computing Slow training           Use Google Colab and
  resources                                       lightweight models

  Incomplete or           Poor model quality      Document sources, clean
  inconsistent datasets                           data and report
                                                  limitations

  Dataset geographical    Poor Kenyan field       Use local validation
  bias                    performance             data and location-based
                                                  testing

  Controlled disease      Weak real-world disease Validate on field
  images                  detection               images

  Missing weather data    Unreliable              Show missing-data
                          recommendations         status and avoid
                                                  unsupported predictions

  Different data          Incorrect joins         Align spatial and
  resolutions                                     temporal units
                                                  carefully

  Model overfitting       Poor generalisation     Use appropriate splits,
                                                  validation and external
                                                  testing

  External API downtime   Incomplete analysis     Add timeouts, caching
                                                  where appropriate and
                                                  graceful errors

  Excessive project scope Delayed completion      Deliver the MVP in
                                                  phases

  Misleading              Poor farm decisions     Explain uncertainty and
  recommendations                                 position the system as
                                                  decision support
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 18. Acceptance Criteria

The initial release will be considered functionally complete when:

-   [ ] A user can register, log in and log out.
-   [ ] A user can create and manage farm records.
-   [ ] Farm data is stored in PostgreSQL.
-   [ ] The system can retrieve and display supported weather
    information.
-   [ ] The system can retrieve or accept soil information and identify
    its source.
-   [ ] A user can upload a supported crop image and receive a disease
    prediction.
-   [ ] The planting module can produce a recommendation for supported
    crops and locations when required data exists.
-   [ ] The yield module can produce an estimate using validated model
    inputs.
-   [ ] The irrigation module can calculate or recommend water
    requirements using documented methods.
-   [ ] The suitability module can evaluate a supported crop against
    available soil and weather information.
-   [ ] The Decision Engine can combine relevant outputs and explain its
    result.
-   [ ] The application identifies missing, stale or uncertain data.
-   [ ] Predictions are stored with relevant timestamps and model or
    algorithm versions.
-   [ ] Users cannot access another user's private farm records.
-   [ ] The frontend works on desktop and mobile browsers.
-   [ ] Core APIs and services have automated tests.
-   [ ] Model evaluation results and dataset limitations are documented.

------------------------------------------------------------------------

## 19. Important Agricultural and Ethical Limitations

AgroMind is an agricultural decision-support tool. It is not a
substitute for professional agricultural extension advice, laboratory
soil analysis or field inspection.

-   Disease predictions are not guaranteed diagnoses.
-   Yield estimates are not guaranteed harvest quantities.
-   Planting recommendations depend on location, crop, season and the
    quality of available weather information.
-   Irrigation recommendations depend on the accuracy of crop, soil and
    weather inputs.
-   Soil map estimates are not equivalent to direct farm sampling.
-   The system must not present missing information as favourable
    conditions.
-   Users should be encouraged to seek qualified advice for high-impact
    decisions or uncertain results.

------------------------------------------------------------------------

## 20. Final Project Definition

**AgroMind -- Intelligent Agricultural Decision Support System** is a
modular, web-based agricultural intelligence platform built with React,
TypeScript, Tailwind CSS, FastAPI, Python and PostgreSQL. It integrates
five agricultural analysis modules---crop disease detection,
planting-period recommendation, crop yield prediction, irrigation
recommendation and soil-weather suitability---through a central,
explainable decision engine.

Machine learning models will be developed and evaluated using Google
Colab and relevant agricultural datasets. The trained models will be
deployed through the FastAPI backend, while the React frontend will
provide farmers with an accessible interface for managing farms,
requesting analyses, viewing recommendations and reviewing historical
results.

The central research and innovation contribution is the integration of
multiple predictive and agricultural analysis methods into one
coordinated decision-support framework, with transparent explanations,
data provenance and uncertainty communication.

**Recommended initial implementation order:** establish the web
application and database, prepare the datasets, train the disease and
yield models, develop the remaining modules, then implement and evaluate
the integrated decision engine.
