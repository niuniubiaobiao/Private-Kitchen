#!/usr/bin/env python3
"""
智能菜单管理系统 - 后端API
"""

import json
import os
from fastapi import FastAPI, Form, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any

# 初始化FastAPI应用
app = FastAPI(
    title="智能菜单管理系统",
    description="用于餐厅菜单管理的API服务",
    version="1.0.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境应该限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据存储文件
DB_FILE = "smart_menu.db"

# 初始化数据
DISHES: List[Dict[str, Any]] = []
CATEGORIES: List[str] = []
CUISINES: List[str] = []

# 内部API访问检查依赖
def internal_only(request: Request):
    """检查请求是否来自内部网络"""
    client_host = request.client.host
    # 允许的内部IP范围
    allowed_ips = ["127.0.0.1", "localhost"]
    
    if client_host not in allowed_ips:
        raise HTTPException(status_code=403, detail="Forbidden")
    return client_host

# 加载数据
def load_data():
    """从数据库文件加载数据"""
    global DISHES, CATEGORIES, CUISINES
    
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                DISHES = data.get("dishes", [])
                CATEGORIES = data.get("categories", [])
                CUISINES = data.get("cuisines", [])
        except json.JSONDecodeError:
            print("警告：数据库文件损坏，使用默认数据")
            DISHES = []
            CATEGORIES = []
            CUISINES = []
    else:
        # 默认数据
        DISHES = []
        CATEGORIES = ["热菜", "凉菜", "汤品", "主食", "甜点", "饮品"]
        CUISINES = ["中式", "西式", "日式", "韩式", "东南亚"]
        # 保存默认数据
        save_data()

def save_data():
    """保存数据到数据库文件"""
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "dishes": DISHES,
            "categories": CATEGORIES,
            "cuisines": CUISINES
        }, f, ensure_ascii=False, indent=2)

# 菜品相关API

@app.get("/api/dishes")
async def get_dishes():
    """获取所有菜品"""
    return {"dishes": DISHES}

@app.post("/api/dishes", dependencies=[Depends(internal_only)])
async def create_dish(
    name: str = Form(...),
    category: str = Form(...),
    cuisine: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    cost: float = Form(...),
    image_url: str = Form(...),
    ingredients: str = Form(None),
    tags: str = Form(None),
    is_special: bool = Form(False),
    is_available: bool = Form(True)
):
    """创建新菜品"""
    # 解析JSON字段
    ingredients_list = json.loads(ingredients) if ingredients else []
    tags_list = json.loads(tags) if tags else []

    # 创建菜品对象
    dish_data = {
        "name": name,
        "category": category,
        "cuisine": cuisine,
        "description": description,
        "price": price,
        "cost": cost,
        "image_url": image_url,
        "ingredients": ingredients_list,
        "tags": tags_list,
        "is_special": is_special,
        "is_available": is_available
    }

    DISHES.append(dish_data)

    # 保存数据
    save_data()

    return {"status": "success", "name": name}

# 分类相关API

@app.get("/api/categories")
async def get_categories():
    """获取所有分类"""
    return {"categories": CATEGORIES}

@app.post("/api/categories", dependencies=[Depends(internal_only)])
async def create_category(category: str = Form(...)):
    """创建新分类"""
    if category not in CATEGORIES:
        CATEGORIES.append(category)
        save_data()
    return {"status": "success", "category": category}

# 菜系相关API

@app.get("/api/cuisines")
async def get_cuisines():
    """获取所有菜系"""
    return {"cuisines": CUISINES}

@app.post("/api/cuisines", dependencies=[Depends(internal_only)])
async def create_cuisine(cuisine: str = Form(...)):
    """创建新菜系"""
    if cuisine not in CUISINES:
        CUISINES.append(cuisine)
        save_data()
    return {"status": "success", "cuisine": cuisine}

# 主函数
if __name__ == "__main__":
    import sys
    import uvicorn
    
    # 加载数据
    load_data()
    
    # 获取端口号
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    
    # 启动服务器
    uvicorn.run(app, host="0.0.0.0", port=port)
