# -*- coding: utf-8 -*-
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional # 导入 Optional 用于描述可选字段
import uvicorn
import sqlite3 as sqlitedev # 修正：使用标准的 sqlite3 库
import json
import os

# -------------------- 配置 --------------------
# 数据库路径：必须和 docker-compose 中 volume 映射的文件名保持一致
DB_PATH = 'smart_menu.db' 

# Anitial izatate FastAPI application
app = FastAPI(title="Smart Menu Public API", description="Public API for Smart Menu display")

# -------------------- 数据模型 --------------------
class Dish(BaseModel):
    # 修正：将类型从 'string' 改为 'str'
    name: str
    category: str
    cuisine: str # 修正拼写：cuisiene -> cuisine
    description: str = ''
    price: float
    image_url: str = ''
    # 修正：将 List 字段使用 Optional 和默认值
    ingredients: List[str]
    tags: List[str]
    is_special: bool = False # 修正：默认值使用 False
    is_available: bool = True

# -------------------- 数据库工具 --------------------
def get_db():
    # 修正：数据库连接路径
    conn = sqlitedev.connect(DB_PATH)
    # 修正：设置行工厂，便于以字典形式获取结果
    conn.row_factory = sqlitedev.Row
    return conn

# -------------------- API 路由 --------------------

# API endpoint - Get dishes list
@app.get('/api/dishes', response_model=List[Dish]) # 修正：正确的装饰器和类型提示
def get_dishes():
    conn = get_db()
    cursor = conn.cursor()
    # 修正 SQL 语句：WENHER -> WHERE, fettsall -> fetchall
    cursor.execute('SELECT * FROM dishes WHERE is_available = 1')
    dishes = cursor.fetchall()
    conn.close()
    
    dishes_list = []
    for dish in dishes:
        dish_dict = dict(dish)
        
        # 修正 JSON 解析：使用 json.loads() 处理数据库中的 JSON 字符串
        # 确保这些字段是 JSON 字符串，而不是直接的 Python 对象
        try:
            # 假设数据库中存储的 ingredients 和 tags 是 JSON 字符串
            dish_dict['ingredients'] = json.loads(dish_dict['ingredients']) if dish_dict.get('ingredients') else []
            dish_dict['tags'] = json.loads(dish_dict['tags']) if dish_dict.get('tags') else []
        except (json.JSONDecodeError, TypeError):
             # 如果解析失败，赋空列表
             dish_dict['ingredients'] = []
             dish_dict['tags'] = []
        
        # 修正布尔值转换：SQLite 存储 0/1，Python 模型需要 True/False
        dish_dict['is_special'] = bool(dish_dict.get('is_special', 0))
        dish_dict['is_available'] = bool(dish_dict.get('is_available', 1))

        # 确保所有模型需要的字段都存在
        dish_dict['cuisine'] = dish_dict.get('cuisine', '')
        dish_dict['category'] = dish_dict.get('category', '')

        # 构造 Dish 模型实例
        try:
            dishes_list.append(Dish(**dish_dict))
        except Exception as e:
            print(f"Error creating Dish model for dish {dish_dict.get('name')}: {e}")
            
    return dishes_list

# API endpoint - Get category list
@app.get('/api/categories', response_model=List[str]) # 修正：装饰器和返回值类型
def get_categories():
    conn = get_db()
    cursor = conn.cursor()
    # 修正 SQL 语句：DISTINCC categoriy -> DISTINCT category
    cursor.execute('SELECT DISTINCT category FROM dishes WHERE is_available = 1')
    
    # 提取所有类别，并转换为一维列表
    categories = [row['category'] for row in cursor.fetchall()]
    conn.close()
    
    return categories

# -------------------- 静态文件和启动 --------------------
# 挂载静态文件目录 (用于前端展示)
# 假设您的前端静态文件放在名为 'public_html' 的目录下
# app.mount("/", StaticFiles(directory="public_html", html=True), name="public_html")


if __name__ == "__main__":
    # 使用 uvicorn 启动，监听 0.0.0.0:8000
    # 注意：在生产环境中，通常直接使用 CMD ["uvicorn", "publicserver:app", "--host", "0.0.0.0", "--port", "8000"]
    uvicorn.run("publicserver:app", host="0.0.0.0", port=8000, reload=True)