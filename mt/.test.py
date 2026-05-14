from fastapi import FastAPI, HTTPException,Request
from pydantic import BaseModel
from datetime import datetime
from fastapi.responses import JSONResponse

app = FastAPI(
    title="商家库存管理",
    description="AI agent对接商家库存",
    version="0.1.0",
)

# @app.exception_handlers(HTTPException):
# def http_exception_handle(request: Request, exc: HTTPException):
#     return JSONResponse



class RequestBusiness[T](BaseModel):
    code :int = 200
    message: str ="success"
    data: T | None = None
    @classmethod
    def ok (cls,data: T | None) -> "RequestBusiness[T]":
        return cls(code=200,message="success",data=data)
    @classmethod
    def created (cls,data: T) -> "RequestBusiness[T]":
        return cls(code=201,message="created",data=data)


class Business(BaseModel):
    id: int
    name: str
    address: str
    phone: str
    email: str
    status: str
    create_time: str
    update_time: str

class CreateBusiness(BaseModel):
    name: str
    address: str
    phone: str
    email: str

class UpdateBusiness(BaseModel):
    name: str | None =  None
    address: str | None =  None
    phone: str | None = None
    email: str | None = None
    status: str | None = None



fake_all_business_db = [
    {
        "id": 1,
        "name": "商家1",
        "address": "地址1",
        "phone": "1234567890",
        "email": "1234567890@qq.com",
        "status": "正常",
        "create_time": "2021-01-01 00:00:00",
        "update_time": "2021-01-01 00:00:00",
    },
    {
        "id": 2,
        "name": "商家2",
        "address": "地址2",
        "phone": "1234567891",
        "email": "1234567892@qq.com",
        "status": "正常",
        "create_time": "2021-01-01 00:00:00",
        "update_time": "2021-01-01 00:00:00",
    }
]

@app.get("/", tags=["测试"])
def test():
    return "hello world"

@app.get("/api/v1/all_business",response_model=RequestBusiness[list[Business]], tags=["获取全部商家信息"])
def get_all_business():
    return RequestBusiness.ok( data = fake_all_business_db)

@app.get("/api/v1/all_business/{business_id}", response_model=RequestBusiness[Business],tags=["获取单个商家信息"])
def get_business(business_id: int):
    for business in fake_all_business_db:
        if business["id"] == business_id:
            return RequestBusiness.ok(data = business)
    raise HTTPException(status_code=404, detail="商家不存在")

@app.post("/api/v1/all_business", tags=["添加商家信息"],response_model=RequestBusiness[Business],status_code=201)
def add_business(business_message: CreateBusiness):
    new_id = max((s["id"] for s in fake_all_business_db),default= 0 )+1
    new_business = {"id": new_id,**business_message.model_dump(),
                    "status":"正常",
                    "create_time":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "update_time":datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
    fake_all_business_db.append(new_business)
    return RequestBusiness.created(new_business)

@app.put("/api/v1/all_business/{business_id}", response_model=RequestBusiness[Business],status_code=200,tags=["更新商家信息"])
def update_business(business_id: int,business_information:UpdateBusiness):
    for index,s in enumerate(fake_all_business_db):
        if s["id"] == business_id:
            updated = {**s,**business_information.model_dump(exclude_unset=True)}
            fake_all_business_db[index] = updated
            return RequestBusiness.ok(updated)
    raise HTTPException(status_code=404,detail= f" 您查询的商家id为{business_id}的商家信息不存在")

@app.delete("/api/v1/all_business/{business_id}",response_model=RequestBusiness[None], tags=["删除商家信息"])
def delete_business(business_id: int):
    for s in fake_all_business_db:
        if s["id"] == business_id:
            fake_all_business_db.remove(s)
            return RequestBusiness(code=200, message="删除成功", data=None)
    raise HTTPException(status_code=404,detail= f" 您查询的商家id为{business_id}的商家信息不存在")












