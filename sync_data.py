#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据同步脚本 - 用于在内部和外部服务器之间同步菜单数据
"""

import requests
import json
import time
import logging
import argparse
import os

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sync_data.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 同步历史记录管理
class SyncHistory:
    def __init__(self, history_file='sync_history.json'):
        self.history_file = history_file
        self.history = self.load_history()
    
    def load_history(self):
        """加载同步历史记录"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                logger.warning(f"无法解析历史记录文件 {self.history_file}，创建新文件")
        # 默认历史记录格式
        return {
            'last_sync_time': 0,
            'sync_records': []
        }
    
    def save(self):
        """保存同步历史记录"""
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
    
    def update_last_sync_time(self):
        """更新最后同步时间"""
        self.history['last_sync_time'] = time.time()
    
    def add_sync_record(self, record):
        """添加同步记录"""
        self.history['sync_records'].append({
            'timestamp': time.time(),
            **record
        })
        # 只保留最近100条记录
        if len(self.history['sync_records']) > 100:
            self.history['sync_records'] = self.history['sync_records'][-100:]

# 数据同步类
class DataSync:
    def __init__(self):
        self.internal_api_url = 'http://localhost:8000/api'  # 内部API地址
        self.external_api_url = 'http://localhost:8090/api'  # 外部API地址
        self.history = SyncHistory()
    
    def fetch_internal_data(self, endpoint):
        """从内部API获取数据"""
        try:
            response = requests.get(f'{self.internal_api_url}/{endpoint}')
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"获取内部数据失败 ({endpoint}): {e}")
            return None
    
    def sync_to_external(self, endpoint, data):
        """将数据同步到外部API"""
        try:
            response = requests.post(f'{self.external_api_url}/{endpoint}', json=data)
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"同步数据到外部失败 ({endpoint}): {e}")
            return False
    
    def sync_all_data(self):
        """同步所有数据"""
        start_time = time.time()
        logger.info("开始全量数据同步...")
        
        sync_results = {
            'dishes': False,
            'categories': False,
            'cuisines': False
        }
        
        # 同步菜品数据
        dishes = self.fetch_internal_data('dishes')
        if dishes:
            sync_results['dishes'] = self.sync_to_external('dishes', dishes)
        
        # 同步分类数据
        categories = self.fetch_internal_data('categories')
        if categories:
            sync_results['categories'] = self.sync_to_external('categories', categories)
        
        # 同步菜系数据
        cuisines = self.fetch_internal_data('cuisines')
        if cuisines:
            sync_results['cuisines'] = self.sync_to_external('cuisines', cuisines)
        
        # 更新同步历史
        end_time = time.time()
        duration = end_time - start_time
        self.history.update_last_sync_time()
        self.history.add_sync_record({
            'duration': duration,
            'results': sync_results,
            'success': all(sync_results.values())
        })
        self.history.save()
        
        logger.info(f'全量数据同步完成，耗时 {duration:.2f} 秒')
        logger.info(f'同步结果: {sync_results}')
        
        return all(sync_results.values())
    
    def run_periodic_sync(self, interval=3600):
        """运行定期同步服务"""
        logger.info(f'启动定期同步服务，间隔 {interval} 秒')
        try:
            while True:
                self.sync_all_data()
                logger.info(f'等待 {interval} 秒进行下一次同步...')
                time.sleep(interval)
        except KeyboardInterrupt:
            logger.info('定期同步服务已停止')

# 主函数
if __name__ == '__main__':
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='数据同步脚本')
    parser.add_argument('--once', action='store_true', help='仅运行一次同步')
    parser.add_argument('--interval', type=int, default=3600, help='同步间隔（秒）')
    args = parser.parse_args()
    
    sync = DataSync()
    
    if args.once:
        # 仅运行一次同步
        logger.info('执行单次同步...')
        success = sync.sync_all_data()
        exit(0 if success else 1)
    else:
        # 运行定期同步服务
        sync.run_periodic_sync(interval=args.interval)
