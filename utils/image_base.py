# utils/image_base.py
from PIL import Image, ImageFont
import os
import hashlib
import time
from pathlib import Path

class ImageBase:
    """Базовый класс для работы с изображениями с кэшированием"""
    
    # Статические кэши (общие для всех экземпляров)
    _fonts = {}          # Кэш шрифтов
    _backgrounds = {}    # Кэш фоновых изображений
    
    @classmethod
    def get_font(cls, font_path, size):
        """Получает шрифт из кэша или загружает его"""
        cache_key = f"{font_path}_{size}"
        if cache_key not in cls._fonts:
            try:
                if not os.path.exists(font_path):
                    print(f"⚠️ Шрифт не найден: {font_path}, использую стандартный")
                    cls._fonts[cache_key] = ImageFont.load_default()
                else:
                    cls._fonts[cache_key] = ImageFont.truetype(font_path, size)
                    print(f"✅ Загружен шрифт: {os.path.basename(font_path)} ({size}px)")
            except Exception as e:
                print(f"❌ Ошибка загрузки шрифта {font_path}: {e}")
                cls._fonts[cache_key] = ImageFont.load_default()
        return cls._fonts[cache_key]
    
    @classmethod
    def get_background(cls, template_path, target_size=None):
        """Загружает фон один раз и кэширует"""
        cache_key = f"{template_path}_{target_size}"
        if cache_key not in cls._backgrounds:
            if not os.path.exists(template_path):
                raise FileNotFoundError(f"Шаблон не найден: {template_path}")
            
            bg = Image.open(template_path).convert('RGBA')
            
            # Уменьшаем размер если нужно
            if target_size and bg.size != target_size:
                bg = bg.resize(target_size, Image.Resampling.LANCZOS)
                print(f"✅ Фон уменьшен с {bg.size} до {target_size}")
            
            cls._backgrounds[cache_key] = bg
            print(f"✅ Фон загружен в кэш: {os.path.basename(template_path)}")
        
        return cls._backgrounds[cache_key].copy()
    
    @staticmethod
    def ensure_cache_dirs():
        """Создает необходимые папки для кэша"""
        dirs = ['cache/avatars', 'cache/profiles']
        for dir_path in dirs:
            os.makedirs(dir_path, exist_ok=True)
            print(f"✅ Папка создана/проверена: {dir_path}")
        return dirs
    
    @staticmethod
    def clean_old_cache(max_age_hours=24, max_size_mb=500):
        """Удаляет старые файлы кэша"""
        cache_dirs = ['cache/avatars', 'cache/profiles']
        total_size = 0
        deleted = 0
        now = time.time()
        
        for cache_dir in cache_dirs:
            if not os.path.exists(cache_dir):
                continue
                
            for file_path in Path(cache_dir).glob('*.png'):
                file_age = now - file_path.stat().st_mtime
                file_size = file_path.stat().st_size / (1024 * 1024)
                
                # Удаляем файлы старше 24 часов
                if file_age > max_age_hours * 3600:
                    file_path.unlink()
                    deleted += 1
                else:
                    total_size += file_size
        
        # Если превышен размер, удаляем самые старые
        if total_size > max_size_mb:
            files = []
            for cache_dir in cache_dirs:
                if os.path.exists(cache_dir):
                    files.extend(Path(cache_dir).glob('*.png'))
            
            # Сортируем по времени изменения
            files.sort(key=lambda x: x.stat().st_mtime)
            
            # Удаляем пока не войдем в лимит
            for file_path in files:
                if total_size <= max_size_mb:
                    break
                file_size = file_path.stat().st_size / (1024 * 1024)
                file_path.unlink()
                total_size -= file_size
                deleted += 1
        
        if deleted > 0:
            print(f"🧹 Очистка кэша: удалено {deleted} файлов, текущий размер {total_size:.1f} МБ")