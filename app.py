from fastapi import FastAPI , Path , HTTPException , Query
from fastapi.responses import JSONResponse
import json
from pydantic import BaseModel , Field , computed_field
from typing import Annotated , Literal , Optional

app = FastAPI()

class Patient(BaseModel):
    id: Annotated[str,Field(...,description="Id os the patient",example='P001')] 
    name: Annotated[str,Field(...,description="Name of the patient")]
    city: Annotated[str,Field(...,description="City of the patient")]
    age: Annotated[int,Field(...,gt=0,lt=120,description="Age of the patient")]
    gender: Annotated[Literal['male','female','others'],Field(...,description="Gender of the patient")]
    height: Annotated[float,Field(...,description="Height of the patient in mtrs")]
    weight: Annotated[float,Field(...,description="Weight of the patient in kg")]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight/(self.height**2),2)
        return bmi

    @computed_field
    @property 
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return "Underweight"
        elif self.bmi < 25:
            return "Normal"
        elif self.bmi < 30:
            return "Overweight"
        else:
            return "Obese"

class PatientUpdate(BaseModel):
    name: Annotated[Optional[str],Field(default=None)]
    city: Annotated[Optional[str],Field(default=None)]
    age: Annotated[Optional[int],Field(default=None,gt=0)]
    gender: Annotated[Optional[Literal['male','female','others']],Field(default=None)]
    height: Annotated[Optional[float],Field(default=None,gt=0)]
    weight: Annotated[Optional[float],Field(default=None,gt=0)]

def load_data():
    with open("patients.json", "r") as f:
        data = json.load(f)
    return data

def save_data(data):
    with open("patients.json", "w") as f:
        json.dump(data,f)
    

@app.get("/")
def welcome():
    return {"message": "Welcome to Patient Management System!"}

@app.get("/about")
def about():
    return {"status": "A fully functional Patient Management System"}

@app.get("/view")
def view():
    return load_data()

@app.get("/patients/{patient_id}")
def get_patient(patient_id : str = Path(...,description="The ID of the patient to retrieve",example="P001")):
    data = load_data()
    if patient_id in data:
        return data[patient_id]
    raise HTTPException(status_code=404, detail="Patient not found")

@app.get("/sort")
def sort_patients(sort_by: str = Query(..., description="Sort one the basis of height,weight and bmi"), order: str = Query('asc', description="Order of sorting: asc or desc")):
    
    valid_sort_fields = ['height', 'weight', 'bmi'] 

    if sort_by not in valid_sort_fields:
        raise HTTPException(status_code=400, detail="Invalid sort field")
    if order not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid sort order")

    data = load_data()
    sorted_data = sorted(data.items(), key=lambda x: x[1][sort_by], reverse=(order == "desc"))
    return dict(sorted_data)


@app.post('/create')
def create_patient(patient: Patient):
    data = load_data()

    if patient.id in data:
        raise HTTPException(status_code=400, detail="Patient already exists")
    
    data[patient.id] = patient.model_dump(exclude=['id'])

    save_data(data)

    return JSONResponse(status_code=201  , content={"message": "Patient created successfully"})

@app.put('/edit/{patient_id}')
def edit_patient(patient_id: str, patient_update: PatientUpdate):
    data = load_data()

    if patient_id not in data:
        return HTTPException(status_code=404,detail="Patient not found")
    
    existing_patient_info = data[patient_id]

    updated_patient_info = patient_update.model_dump(exclude_unset=True)

    for key, value in updated_patient_info.items():
        existing_patient_info[key] = value

    #existing_patient_info -> pydantic object -> updated bmi + verdict
    existing_patient_info['id'] = patient_id
    patient_pydantic_obj = Patient(**existing_patient_info)
    #-> pydantic object -> dict
    existing_patient_info = patient_pydantic_obj.model_dump(exclude='id')

    # add the data to dict
    data[patient_id] = existing_patient_info

    # save the data 
    save_data(data)

    return JSONResponse(status_code=200,content={"message":"Patient Updated"})


@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str):
    data = load_data()
    if patient_id not in data:
        return HTTPException(status_code=404,detail="Patient not found")
    del data[patient_id]
    save_data(data)
    return JSONResponse(status_code=200,content={"message":"Patient Deleted"})