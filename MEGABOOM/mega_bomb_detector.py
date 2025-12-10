"""
MEGA 💣 数字检测系统
独立运行，完全独立的检测应用
检测MEGA 💣下方的数字，当数字停止1.2秒（1200ms）时立即警报三声
"""

import sys
import os
import time
import re
from datetime import datetime, timedelta, date

# 设置控制台编码为UTF-8
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
    sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())
    
    # 隐藏控制台窗口
    try:
        import ctypes
        from ctypes import wintypes
        
        # 获取控制台窗口句柄
        kernel32 = ctypes.windll.kernel32
        console_window = kernel32.GetConsoleWindow()
        
        if console_window:
            # 隐藏控制台窗口
            # SW_HIDE = 0
            user32 = ctypes.windll.user32
            user32.ShowWindow(console_window, 0)  # 0 = SW_HIDE
    except Exception as e:
        pass  # 如果设置失败，忽略错误

try:
    from PyQt6.QtWidgets import (QApplication, QMessageBox, QMainWindow, 
                                QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
                                QTextEdit, QScrollArea, QCheckBox, QLineEdit)
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QRect
    from PyQt6.QtGui import (QPainter, QPen, QColor, QFont, QLinearGradient, 
                            QBrush, QGradient)
    import pyautogui
    import numpy as np
    import cv2
    import pytesseract
    from pytesseract import Output
    import winsound
    import json
    import requests
    import threading
except ImportError as e:
    print(f"[错误] 缺少必要的库: {e}")
    print("[提示] 请运行: pip install PyQt6 opencv-python numpy pyautogui pytesseract Pillow requests")
    input("按Enter键退出...")
    sys.exit(1)


class LogWriter:
    """日志写入器 - 将输出重定向到日志窗口"""
    def __init__(self, text_widget):
        self.text_widget = text_widget
        self.buffer = []
    
    def write(self, text):
        if text.strip():  # 只写入非空内容
            self.buffer.append(text)
            # 限制缓冲区大小（保留最后500行）
            if len(self.buffer) > 500:
                self.buffer.pop(0)
            
            # 直接更新文本（使用QTimer确保在主线程中执行）
            QTimer.singleShot(0, lambda: self.update_text())
    
    def update_text(self):
        """更新日志文本"""
        try:
            if self.text_widget:
                # 只显示最后100行
                text = ''.join(self.buffer[-100:])
                self.text_widget.setPlainText(text)
                # 自动滚动到底部
                scrollbar = self.text_widget.verticalScrollBar()
                scrollbar.setValue(scrollbar.maximum())
        except:
            pass
    
    def flush(self):
        pass


class GradientButton(QPushButton):
    """渐变发光按钮 - 类似SCREEN和BALANCE按钮样式，带闪烁边框"""
    
    def __init__(self, text, text_color, glow_color, parent=None):
        super().__init__(text, parent)
        self.text_color = text_color  # 文字颜色（如粉红色、黄色）
        self.glow_color = glow_color   # 发光边框颜色（如浅蓝色、深紫色）
        self.hover_effect = False
        self.glow_intensity = 0  # 闪烁强度（0-255）
        self.glow_direction = 1  # 闪烁方向（1增加，-1减少）
        
        # 设置按钮属性（紧凑尺寸）
        self.setMinimumHeight(40)
        self.setMinimumWidth(120)
        self.setMaximumHeight(45)
        
        # 创建闪烁定时器
        self.glow_timer = QTimer(self)
        self.glow_timer.timeout.connect(self.update_glow)
        self.glow_timer.start(50)  # 每50ms更新一次，实现闪烁效果
        
    def update_glow(self):
        """更新闪烁效果"""
        self.glow_intensity += self.glow_direction * 15
        if self.glow_intensity >= 255:
            self.glow_intensity = 255
            self.glow_direction = -1
        elif self.glow_intensity <= 100:
            self.glow_intensity = 100
            self.glow_direction = 1
        self.update()
        
    def enterEvent(self, event):
        """鼠标进入"""
        self.hover_effect = True
        self.update()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """鼠标离开"""
        self.hover_effect = False
        self.update()
        super().leaveEvent(event)
    
    def paintEvent(self, event):
        """绘制渐变和发光效果（优化美观度）"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect()
        corner_radius = 8  # 减小圆角，更紧凑
        
        # 绘制闪烁发光边框（多层效果，从外到内，增强视觉效果）
        if self.hover_effect:
            # 悬停时增强发光（更多层，更亮）
            for i in range(6, 0, -1):
                alpha = min(40 + i * 12 + int(self.glow_intensity * 0.4), 255)
                glow_pen = QPen(QColor(
                    self.glow_color.red(),
                    self.glow_color.green(),
                    self.glow_color.blue(),
                    alpha
                ), i * 2.5)
                glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(glow_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(rect.adjusted(-i, -i, i, i), corner_radius + i, corner_radius + i)
        else:
            # 正常状态闪烁发光（增强效果）
            for i in range(4, 0, -1):
                alpha = min(25 + i * 12 + int(self.glow_intensity * 0.5), 255)
                glow_pen = QPen(QColor(
                    self.glow_color.red(),
                    self.glow_color.green(),
                    self.glow_color.blue(),
                    alpha
                ), i * 2.5)
                glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(glow_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(rect.adjusted(-i, -i, i, i), corner_radius + i, corner_radius + i)
        
        # 绘制按钮背景渐变（增强层次感和深度）
        bg_gradient = QLinearGradient(0, 0, 0, rect.height())
        if self.hover_effect:
            # 悬停时更亮，带微妙的颜色渐变
            bg_gradient.setColorAt(0, QColor(60, 60, 60, 220))
            bg_gradient.setColorAt(0.5, QColor(45, 45, 45, 200))
            bg_gradient.setColorAt(1, QColor(25, 25, 25, 220))
        else:
            # 正常状态，更深的渐变
            bg_gradient.setColorAt(0, QColor(45, 45, 45, 180))
            bg_gradient.setColorAt(0.5, QColor(35, 35, 35, 160))
            bg_gradient.setColorAt(1, QColor(15, 15, 15, 180))
        
        painter.setBrush(QBrush(bg_gradient))
        # 添加内边框，增强立体感
        inner_border = QPen(QColor(80, 80, 80, 80), 1)
        inner_border.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(inner_border)
        painter.drawRoundedRect(rect.adjusted(3, 3, -3, -3), corner_radius, corner_radius)
        
        # 添加高光效果（顶部高光）
        highlight_gradient = QLinearGradient(0, rect.top(), 0, rect.top() + rect.height() * 0.3)
        highlight_gradient.setColorAt(0, QColor(255, 255, 255, 30))
        highlight_gradient.setColorAt(1, QColor(255, 255, 255, 0))
        painter.setBrush(QBrush(highlight_gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(rect.adjusted(3, 3, -3, -3), corner_radius, corner_radius)
        
        # 绘制文字（紧凑尺寸）
        font = QFont("Segoe UI Semibold", 12, QFont.Weight.Bold)  # 减小字体
        font.setBold(True)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.5)  # 减少字间距
        painter.setFont(font)
        
        # 文字阴影（多层阴影，增强立体感）
        shadow_color = QColor(0, 0, 0, 220)
        for offset_x, offset_y, alpha in [(3, 3, 200), (2, 2, 150), (1, 1, 100)]:
            shadow_pen = QPen(QColor(shadow_color.red(), shadow_color.green(), shadow_color.blue(), alpha), 2)
            painter.setPen(shadow_pen)
            painter.drawText(rect.translated(offset_x, offset_y), Qt.AlignmentFlag.AlignCenter, self.text())
        
        # 主文字（清晰显示，增强对比度和亮度）
        bright_text_color = QColor(
            min(self.text_color.red() + 40, 255),
            min(self.text_color.green() + 40, 255),
            min(self.text_color.blue() + 40, 255)
        )
        text_pen = QPen(bright_text_color, 3)
        text_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        text_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(text_pen)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())


class RegionOverlay(QWidget):
    """区域覆盖层 - 显示选择的检测区域框"""
    
    def __init__(self, region_rect, parent=None):
        super().__init__(parent)
        self.region_rect = region_rect
        
        # 设置窗口属性 - 全屏覆盖，点击穿透
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowDoesNotAcceptFocus |
            Qt.WindowType.WindowTransparentForInput  # 点击穿透
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)  # 鼠标穿透
        
        # 设置窗口覆盖整个屏幕
        try:
            screens = QApplication.screens()
            if screens:
                screen_geometry = screens[0].geometry()
                self.setGeometry(screen_geometry)
            else:
                self.setGeometry(0, 0, 1920, 1080)
        except:
            self.setGeometry(0, 0, 1920, 1080)
    
    def update_region(self, region_rect):
        """更新区域位置"""
        self.region_rect = region_rect
        self.update()
    
    def paintEvent(self, event):
        """绘制区域框"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        if self.region_rect and not self.region_rect.isNull():
            # 绘制发光边框（多层效果）
            glow_color = QColor(0, 255, 0)  # 绿色
            
            # 外层发光（较淡）
            for i in range(3, 0, -1):
                alpha = 80 + i * 20
                glow_pen = QPen(QColor(glow_color.red(), glow_color.green(), glow_color.blue(), alpha), i * 2)
                painter.setPen(glow_pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(self.region_rect.adjusted(-i, -i, i, i))
            
            # 主边框（较亮）
            main_pen = QPen(QColor(0, 255, 0, 200), 3)
            painter.setPen(main_pen)
            painter.drawRect(self.region_rect)
            
            # 绘制四角标记
            corner_size = 10
            corner_color = QColor(0, 255, 0, 255)
            painter.setBrush(QBrush(corner_color))
            painter.setPen(QPen(corner_color, 2))
            
            # 左上角
            painter.drawRect(self.region_rect.left(), self.region_rect.top(), corner_size, corner_size)
            # 右上角
            painter.drawRect(self.region_rect.right() - corner_size, self.region_rect.top(), corner_size, corner_size)
            # 左下角
            painter.drawRect(self.region_rect.left(), self.region_rect.bottom() - corner_size, corner_size, corner_size)
            # 右下角
            painter.drawRect(self.region_rect.right() - corner_size, self.region_rect.bottom() - corner_size, corner_size, corner_size)
            
            # 不绘制文字标签


class RegionSelector(QWidget):
    """区域选择器"""
    
    region_selected = pyqtSignal(QRect)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择MEGA数字区域")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint |
                            Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # 全屏显示
        try:
            screens = QApplication.screens()
            if screens:
                screen_geometry = screens[0].geometry()
                self.setGeometry(screen_geometry)
            else:
                self.setGeometry(0, 0, 1920, 1080)
        except:
            self.setGeometry(0, 0, 1920, 1080)
        
        self.is_selecting = False
        self.start_point = None
        self.selection_rect = QRect()
        self.region_locked = False
        self.locked_region = None
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 绘制半透明背景
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
        
        if self.region_locked and self.locked_region:
            # 绘制锁定的区域
            painter.setPen(QPen(QColor(0, 255, 0), 3))
            painter.drawRect(self.locked_region)
            
            # 绘制文字提示
            text_rect = QRect(self.locked_region.x(), self.locked_region.y() - 30, 
                            self.locked_region.width(), 30)
            painter.fillRect(text_rect, QColor(0, 0, 0, 180))
            painter.setPen(QPen(QColor(0, 255, 0), 2))
            painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, "区域已锁定，按ESC退出")
        elif not self.selection_rect.isNull():
            # 绘制选择区域
            painter.setPen(QPen(QColor(0, 194, 255), 3))
            painter.drawRect(self.selection_rect)
            
            # 绘制文字提示
            text_rect = QRect(20, 20, 300, 30)
            painter.fillRect(text_rect, QColor(0, 0, 0, 180))
            painter.setPen(QPen(QColor(0, 194, 255), 2))
            painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, "拖拽鼠标选择MEGA数字区域")
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_selecting = True
            self.start_point = event.pos()
            self.selection_rect = QRect()
            self.update()
    
    def mouseMoveEvent(self, event):
        if self.is_selecting:
            self.selection_rect = QRect(self.start_point, event.pos()).normalized()
            self.update()
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_selecting:
            self.is_selecting = False
            if not self.selection_rect.isNull() and self.selection_rect.width() > 10 and self.selection_rect.height() > 10:
                self.locked_region = self.selection_rect
                self.region_locked = True
                self.region_selected.emit(self.locked_region)
                self.update()
                QTimer.singleShot(500, self.close)
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()


class MegaBombDetector(QThread):
    """MEGA 💣 数字检测线程"""
    
    alert_triggered = pyqtSignal(str, float, float, float)  # timestamp, previous, current, drop_amount
    number_updated = pyqtSignal(str)  # 数字更新信号
    
    def __init__(self, check_interval=0.005, detection_region=None):
        super().__init__()
        self.check_interval = check_interval  # 检查间隔（秒）- 优化为0.005秒（5ms）加速检测
        self.running = True
        self.previous_mega_number = None
        self.detection_count = 0
        self.alert_enabled = True  # 警报开关
        self.detection_region = detection_region  # 检测区域（QRect）
        self.same_number_count = 0  # 连续相同数字的次数
        self.last_stable_number = None  # 上一次稳定的数字
        self.debug_mode = False  # 调试模式开关，减少输出提高速度
        # 停止1.2秒（1200ms）触发警报：使用实际时间戳，确保精确触发
        self.stop_alert_threshold = 1.2  # 停止1.2秒（1200ms）触发警报
        self.last_stable_time = None  # 数字开始停止的时间戳（精确时间）
        self.last_valid_first_digit = None  # 上一次有效的第一个数字（用于OCR错误修正）
        self.last_valid_number = None  # 上一次有效的数字（用于趋势验证）
        self.max_valid_number = None  # 历史最大有效数字（用于趋势验证）
        
    def detect_mega_number(self):
        """检测MEGA 💣下方的数字（优化版：针对白底粉红字/红字）"""
        try:
            # 如果指定了检测区域，只截取该区域
            if self.detection_region:
                # 截取指定区域
                x = self.detection_region.x()
                y = self.detection_region.y()
                w = self.detection_region.width()
                h = self.detection_region.height()
                
                try:
                    region_screenshot = pyautogui.screenshot(region=(x, y, w, h))
                    region_image = np.array(region_screenshot)
                    # 前5次检测输出截图信息，便于诊断
                    if self.detection_count <= 5:
                        print(f"[调试] 截图成功: 区域({x}, {y}) {w}x{h}, 图像尺寸: {region_image.shape}")
                        sys.stdout.flush()
                except Exception as e:
                    # 输出错误信息
                    if self.detection_count <= 5 or self.detection_count % 50 == 0:
                        print(f"[错误] 截图区域失败: {e}")
                        sys.stdout.flush()
                    return None
            else:
                # 截取全屏（备用方案）
                try:
                    full_screenshot = np.array(pyautogui.screenshot())
                    region_image = full_screenshot
                except Exception as e:
                    # 只在调试模式输出错误
                    if self.debug_mode:
                        print(f"[错误] 截图全屏失败: {e}")
                    return None
            
            # 转换为RGB格式（确保是3通道）
            if len(region_image.shape) == 2:
                region_image = cv2.cvtColor(region_image, cv2.COLOR_GRAY2RGB)
            elif region_image.shape[2] == 4:  # RGBA
                region_image = cv2.cvtColor(region_image, cv2.COLOR_RGBA2RGB)
            
            # 实时OCR识别，不保存图像（提高性能）
            
            mega_number = None
            
            # 优化：使用针对粉红色字体的预处理方法
            processed_images = self._preprocess_for_pink_text(region_image)
            
            # 优化：使用多种OCR配置，提高识别准确率
            # 针对数字识别优化配置
            # 优化：只使用最快的OCR配置，加速识别（优先使用PSM 7）
            ocr_configs = [
                # PSM 7: 单行文本（最快，优先使用）
                '--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.',
            ]
            
            # 使用优化的OCR方法（尝试多种预处理和OCR配置，找到就立即返回）
            all_ocr_texts = []  # 收集所有OCR识别的文本用于调试
            for img_name, processed_img in processed_images:
                # 对每个预处理图像，尝试多种OCR配置
                for ocr_config in ocr_configs:
                    try:
                        # 优化：快速OCR识别（不获取置信度，减少处理时间）
                        # 如果图像太小，先放大
                        img_height, img_width = processed_img.shape[:2]
                        if img_height < 50 or img_width < 150:
                            scale = max(50 / img_height, 150 / img_width, 3.0)
                            new_w = int(img_width * scale)
                            new_h = int(img_height * scale)
                            processed_img = cv2.resize(processed_img, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
                        
                        # 直接使用image_to_string（最快）
                        number_text = pytesseract.image_to_string(
                            processed_img, 
                            config=ocr_config,
                            timeout=0.3  # 减少超时时间，加速识别
                        ).strip()
                        
                        if number_text:
                            # 修复常见OCR错误字符（提高准确率）
                            number_text = self._fix_ocr_errors(number_text)
                            
                            # 特殊修复：如果识别到2开头，但可能是3（针对"3"被识别成"2"的问题）
                            number_text = self._fix_2_to_3_error(number_text)
                            
                            all_ocr_texts.append(f"{img_name}({ocr_config.split('psm')[1].split()[0]}): '{number_text}'")
                            # 提取完整数字
                            extracted = self._extract_mega_number(number_text)
                            if extracted:
                                # 优化：只验证格式，不验证趋势（加速识别）
                                if self._validate_number_format(extracted):
                                    # 精准显示：接受验证通过的数字
                                    mega_number = extracted
                                    # 更新趋势记录（不影响识别速度）
                                    self._validate_number_trend(extracted)
                                    # 每次检测到数字都输出（用于调试）
                                    if self.detection_count <= 5 or self.detection_count % 50 == 0:
                                        print(f"[MEGA检测] ✓ 检测到: {mega_number} (方法: {img_name}, 检测次数: {self.detection_count})")
                                    sys.stdout.flush()
                                    return mega_number  # 找到就立即返回
                    except Exception as e:
                        # 每50次检测输出一次OCR错误（用于调试）
                        if self.detection_count % 50 == 0:
                            print(f"[调试] OCR识别失败: {e} (方法: {img_name}, 检测次数: {self.detection_count})")
                        sys.stdout.flush()
                        continue
            
            # 每20次检测输出一次未识别到数字，并显示OCR原始识别结果（增加频率以便诊断）
            if self.detection_count % 20 == 0:
                if all_ocr_texts:
                    print(f"[调试] OCR未识别到有效数字 (检测次数: {self.detection_count})")
                    print(f"[调试] OCR原始识别结果: {', '.join(all_ocr_texts[:3])}")  # 只显示前3个结果
                else:
                    print(f"[调试] OCR未识别到任何文本 (检测次数: {self.detection_count})")
                sys.stdout.flush()
            
            # 前5次检测每次都输出OCR结果，便于诊断
            if self.detection_count <= 5:
                if all_ocr_texts:
                    print(f"[调试] 前5次检测 - OCR原始识别结果: {', '.join(all_ocr_texts[:5])}")
                else:
                    print(f"[调试] 前5次检测 - OCR未识别到任何文本")
                sys.stdout.flush()
            return None
            
        except ImportError:
            print(f"[错误] pytesseract未安装，无法进行OCR检测")
            print(f"[提示] 请安装: pip install pytesseract")
            sys.stdout.flush()
            return None
        except Exception as e:
            if self.detection_count % 20 == 0:
                print(f"[MEGA检测] 检测异常: {e}")
                sys.stdout.flush()
            return None
    
    def _preprocess_for_white_bg_pink_text(self, image):
        """
        针对白底粉红字/红字的图像预处理
        返回多种预处理后的图像列表
        """
        processed = []
        
        try:
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            else:
                gray = image.copy()
            
            # 放大图像（提高识别率，特别是前面数字）
            height, width = gray.shape
            # 增加放大倍数，确保数字清晰可辨
            if height < 80 or width < 200:
                scale = max(80 / height, 200 / width, 4.0)  # 提高到4倍
                new_width = int(width * scale)
                new_height = int(height * scale)
                gray = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
                # 应用锐化增强
                kernel_sharpen = np.array([[-1,-1,-1],
                                           [-1, 9,-1],
                                           [-1,-1,-1]])
                gray = cv2.filter2D(gray, -1, kernel_sharpen)
            
            # 方法1: 直接使用灰度图（适合高对比度）
            processed.append(("gray", gray))
            
            # 方法2: 反转颜色（白底变黑底，粉红字变白字）- 适合某些OCR引擎
            inverted = cv2.bitwise_not(gray)
            processed.append(("inverted", inverted))
            
            # 方法3: 增强对比度 + OTSU二值化
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            clahe_img = clahe.apply(gray)
            _, binary_otsu = cv2.threshold(clahe_img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            processed.append(("clahe_otsu", binary_otsu))
            
            # 方法4: 反转 + CLAHE + OTSU
            clahe_inv = clahe.apply(inverted)
            _, binary_otsu_inv = cv2.threshold(clahe_inv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            processed.append(("inverted_clahe_otsu", binary_otsu_inv))
            
            # 方法5: 自适应阈值（适合光照不均）
            adaptive = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            processed.append(("adaptive", adaptive))
            
            # 方法6: 反转 + 自适应阈值
            adaptive_inv = cv2.adaptiveThreshold(
                inverted, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            processed.append(("inverted_adaptive", adaptive_inv))
            
            # 方法7: 高对比度增强（针对粉红/红色字）
            # 分离RGB通道，增强红色通道
            if len(image.shape) == 3:
                r_channel = image[:, :, 0]
                g_channel = image[:, :, 1]
                b_channel = image[:, :, 2]
                
                # 增强红色通道（粉红/红色字通常在红色通道更明显）
                r_enhanced = cv2.convertScaleAbs(r_channel, alpha=2.5, beta=30)
                # 降低绿色和蓝色通道（减少背景干扰）
                g_reduced = cv2.convertScaleAbs(g_channel, alpha=0.7, beta=0)
                b_reduced = cv2.convertScaleAbs(b_channel, alpha=0.7, beta=0)
                
                # 合并通道
                enhanced_rgb = cv2.merge([r_enhanced, g_reduced, b_reduced])
                enhanced_gray = cv2.cvtColor(enhanced_rgb, cv2.COLOR_RGB2GRAY)
                
                # 放大（如果需要）
                if height < 50 or width < 150:
                    scale = max(50 / height, 150 / width, 3.0)
                    new_width = int(width * scale)
                    new_height = int(height * scale)
                    enhanced_gray = cv2.resize(enhanced_gray, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
                
                # OTSU二值化
                _, binary_red = cv2.threshold(enhanced_gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                processed.append(("red_enhanced", binary_red))
            
            # 方法8: 形态学操作去噪
            kernel = np.ones((2, 2), np.uint8)
            cleaned = cv2.morphologyEx(binary_otsu, cv2.MORPH_CLOSE, kernel)
            cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
            processed.append(("cleaned", cleaned))
            
        except Exception as e:
            print(f"[预处理] 图像预处理失败: {e}")
            # 返回至少一个原始灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            else:
                gray = image.copy()
            processed = [("gray_fallback", gray)]
        
        return processed
    
    def _preprocess_for_pink_text(self, image):
        """
        针对粉红色字体的图像预处理（优化版）
        支持：粉红背景+白字 或 白底+粉红字
        """
        processed = []
        
        try:
            # 确保是RGB格式
            if len(image.shape) == 2:
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            elif image.shape[2] == 4:
                image = cv2.cvtColor(image, cv2.COLOR_RGBA2RGB)
            
            height, width = image.shape[:2]
            
            # 放大图像（提高识别率，特别是第一个数字"3"的上半部分）
            # 增加放大倍数，确保数字清晰可辨，避免"3"被识别成"2"
            if height < 80 or width < 200:
                scale = max(80 / height, 200 / width, 4.0)  # 提高到4倍，确保清晰度
                new_width = int(width * scale)
                new_height = int(height * scale)
                image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4)  # 使用更高质量的插值
                height, width = image.shape[:2]
            
            # 优化：只保留最有效的预处理方法，加速识别
            # 方法1: 增强红色/粉色通道（最有效，优先使用）
            r_channel = image[:, :, 0]
            g_channel = image[:, :, 1]
            b_channel = image[:, :, 2]
            
            # 增强红色通道（粉红色数字在红色通道更明显）
            r_enhanced = cv2.convertScaleAbs(r_channel, alpha=3.0, beta=40)
            # 降低绿色和蓝色通道（减少白色背景干扰，突出粉红色数字）
            g_reduced = cv2.convertScaleAbs(g_channel, alpha=0.5, beta=0)
            b_reduced = cv2.convertScaleAbs(b_channel, alpha=0.5, beta=0)
            
            # 合并通道
            enhanced_rgb = cv2.merge([r_enhanced, g_reduced, b_reduced])
            enhanced_gray = cv2.cvtColor(enhanced_rgb, cv2.COLOR_RGB2GRAY)
            
            # CLAHE增强对比度
            clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
            enhanced_clahe = clahe.apply(enhanced_gray)
            
            # OTSU二值化
            _, binary_red = cv2.threshold(enhanced_clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            processed.append(("pink_enhanced_otsu", binary_red))
            
            # 方法4: 标准灰度 + CLAHE + OTSU + 强锐化（重点优化"3"的上半部分）
            if 'gray' not in locals():
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            clahe = cv2.createCLAHE(clipLimit=5.0, tileGridSize=(8, 8))  # 提高对比度限制
            clahe_img = clahe.apply(gray)
            
            # 标准锐化（最有效的方法）
            kernel_sharpen = np.array([[-1,-1,-1],
                                       [-1, 9,-1],
                                       [-1,-1,-1]])
            sharpened = cv2.filter2D(clahe_img, -1, kernel_sharpen)
            _, binary_otsu = cv2.threshold(sharpened, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            processed.append(("clahe_sharp_otsu", binary_otsu))
            
            # 方法3: 反转灰度 + CLAHE + OTSU（备用方法）
            inverted = cv2.bitwise_not(gray)
            clahe_inv = clahe.apply(inverted)
            _, binary_otsu_inv = cv2.threshold(clahe_inv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            processed.append(("inverted_clahe_otsu", binary_otsu_inv))
            
        except Exception as e:
            print(f"[预处理] 图像预处理失败: {e}")
            # 返回至少一个反转灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            else:
                gray = image.copy()
            inverted = cv2.bitwise_not(gray)
            processed = [("inverted_fallback", inverted)]
        
        return processed
    
    def _extract_mega_number(self, text):
        """
        从OCR文本中提取MEGA数字（格式：XXXXXXX.XX，7位整数+小数点+2位小数）
        严格验证格式，确保识别准确率
        """
        if not text:
            return None
        
        # 清理文本：只保留数字、小数点和逗号，保留空格（可能用于分隔）
        text_clean = re.sub(r'[^\d.,\s]', '', text.strip())
        
        if not text_clean:
            return None
        
        # 如果文本包含空格，尝试合并所有数字部分
        if ' ' in text_clean:
            text_clean = text_clean.replace(' ', '')
        
        # 如果文本包含换行符，也合并
        text_clean = text_clean.replace('\n', '').replace('\r', '')
        
        # 提取所有可能的数字
        candidates = []
        
        # 方法1: 优先提取精确7位整数+小数点+2位小数格式（最高优先级）
        pattern_7digits = r'\d{7}\.\d{2}'
        matches_7digits = re.findall(pattern_7digits, text_clean)
        for num in matches_7digits:
            try:
                value = float(num)
                int_part = int(value)
                # 验证：确保整数部分是7位（1000000-9999999）
                if 1000000 <= int_part <= 9999999:
                    formatted = f"{value:.2f}"
                    candidates.append({
                        'number': formatted,
                        'value': value,
                        'priority': 0,  # 最高优先级：完全符合格式
                        'original': num,
                        'is_3_start': num.startswith('3'),
                        'has_decimal': True,
                        'int_digits': 7,
                        'length': len(num)
                    })
            except:
                pass
        
        # 方法1b: 提取8位整数+小数点+2位小数（可能是OCR多识别了一位）
        pattern_8digits = r'\d{8}\.\d{2}'
        matches_8digits = re.findall(pattern_8digits, text_clean)
        for num in matches_8digits:
            try:
                value = float(num)
                int_part = int(value)
                # 尝试修正：去掉最后一位整数
                corrected_int = int_part // 10
                if 1000000 <= corrected_int <= 9999999:
                    corrected_value = float(f"{corrected_int}.{value % 1:.2f}".split('.')[1][:2])
                    corrected_formatted = f"{corrected_value:.2f}"
                    candidates.append({
                        'number': corrected_formatted,
                        'value': corrected_value,
                        'priority': 1,  # 修正后的格式
                        'original': num,
                        'is_3_start': num.startswith('3'),
                        'has_decimal': True,
                        'int_digits': 7,
                        'length': len(corrected_formatted)
                    })
                # 也尝试去掉第一位（如果第一位是误识别）
                if int_part >= 10000000:
                    corrected_int2 = int_part % 10000000
                    if 1000000 <= corrected_int2 <= 9999999:
                        corrected_value2 = float(f"{corrected_int2}.{value % 1:.2f}".split('.')[1][:2])
                        corrected_formatted2 = f"{corrected_value2:.2f}"
                        candidates.append({
                            'number': corrected_formatted2,
                            'value': corrected_value2,
                            'priority': 1,  # 修正后的格式
                            'original': num,
                            'is_3_start': corrected_formatted2.startswith('3'),
                            'has_decimal': True,
                            'int_digits': 7,
                            'length': len(corrected_formatted2)
                        })
            except:
                pass
        
        # 方法1c: 提取5-6位整数+小数点+小数（可能是OCR漏掉了数字，尝试补全）
        pattern_short = r'\d{5,6}\.\d{1,2}'
        matches_short = re.findall(pattern_short, text_clean)
        for num in matches_short:
            try:
                value = float(num)
                int_part = int(value)
                int_digits = len(str(int_part))
                
                # 如果是5位整数，尝试在前面补2位（可能是30xxxxx被识别成xxxxx）
                if int_digits == 5:
                    for prefix in ['30', '29', '31', '20', '21', '40', '41']:
                        try:
                            corrected_int = int(f"{prefix}{int_part}")
                            if 1000000 <= corrected_int <= 9999999:
                                dec_part = int((value % 1) * 100)
                                corrected_value = float(f"{corrected_int}.{dec_part:02d}")
                                corrected_formatted = f"{corrected_value:.2f}"
                                candidates.append({
                                    'number': corrected_formatted,
                                    'value': corrected_value,
                                    'priority': 2,  # 修正后的格式
                                    'original': num,
                                    'is_3_start': corrected_formatted.startswith('3'),
                                    'has_decimal': True,
                                    'int_digits': 7,
                                    'length': len(corrected_formatted)
                                })
                        except:
                            pass
                
                # 如果是6位整数，尝试在前面补1位（2、3或4）
                elif int_digits == 6:
                    for prefix in ['2', '3', '4']:
                        try:
                            corrected_int = int(f"{prefix}{int_part}")
                            if 1000000 <= corrected_int <= 9999999:
                                dec_part = int((value % 1) * 100)
                                corrected_value = float(f"{corrected_int}.{dec_part:02d}")
                                corrected_formatted = f"{corrected_value:.2f}"
                                candidates.append({
                                    'number': corrected_formatted,
                                    'value': corrected_value,
                                    'priority': 2,  # 修正后的格式
                                    'original': num,
                                    'is_3_start': corrected_formatted.startswith('3'),
                                    'has_decimal': True,
                                    'int_digits': 7,
                                    'length': len(corrected_formatted)
                                })
                        except:
                            pass
            except:
                pass
        
        # 方法1d: 提取其他格式（6-8位整数+小数点+1-3位小数，作为备用）
        pattern_flexible = r'\d{6,8}\.\d{1,3}'
        matches_flexible = re.findall(pattern_flexible, text_clean)
        for num in matches_flexible:
            try:
                value = float(num)
                int_part = int(value)
                int_digits = len(str(int_part))
                
                # 只处理接近7位的数字
                if int_digits == 7:
                    formatted = f"{value:.2f}"
                    candidates.append({
                        'number': formatted,
                        'value': value,
                        'priority': 3,  # 较低优先级（小数位数可能不对）
                        'original': num,
                        'is_3_start': num.startswith('3'),
                        'has_decimal': True,
                        'int_digits': 7,
                        'length': len(num)
                    })
            except:
                pass
        
        # 方法1b: 提取带小数点的数字（灵活格式，支持1-3位小数）- 降低阈值：不再限制必须以2或3开头
        pattern_decimal = r'\d+\.\d{1,3}'  # 任何数字 + 小数点 + 1-3位小数
        matches_decimal = re.findall(pattern_decimal, text_clean)
        for num in matches_decimal:
            try:
                value = float(num)
                # 精准显示：保持原始格式，不补0，只确保小数部分是2位
                formatted = f"{value:.2f}"
                candidates.append({
                    'number': formatted,
                    'value': value,
                    'priority': 0 if num.startswith('3') else 1,  # 3开头优先级更高
                    'original': num,
                    'is_3_start': num.startswith('3'),
                    'has_decimal': True,
                    'length': len(num)
                })
            except:
                pass
        
        # 方法2: 提取数字（优先带小数点，如果没有小数点才自动添加）- 降低阈值：不再限制必须以2或3开头
        # 优先匹配：6-9位纯数字（无小数点）- 作为备用方案
        pattern_3_int = r'\d{6,9}'  # 6-10位数字
        matches_3_int = re.findall(pattern_3_int, text_clean)
        for num in matches_3_int:
            try:
                # 如果包含小数点，直接转换（已在方法1处理，这里跳过）
                if '.' in num:
                    continue  # 跳过，已在方法1处理
                elif len(num) >= 7:  # 至少7位数字，假设最后2位是小数（忽略小数点，备用方案）
                    # 无论长度如何，都假设最后2位是小数
                    if len(num) >= 9:  # 9位或更多，取前7位整数，后2位小数
                        int_part = int(num[:7])
                        dec_part = int(num[7:9])
                    elif len(num) == 8:  # 8位数字，前6位整数，后2位小数（补0到7位整数）
                        # 例如 "29479904" → 2947990.40（假设第7位是0）
                        int_part = int(num[:6]) * 10  # 补0
                        dec_part = int(num[6:8])
                    elif len(num) == 7:  # 7位数字，前5位整数，后2位小数（补0到7位整数）
                        # 例如 "2947990" → 2947990.00
                        int_part = int(num[:5]) * 100  # 补00
                        dec_part = int(num[5:7])
                    else:
                        continue
                    
                    value = float(f"{int_part}.{dec_part}")
                    # 精准显示：保持原始格式，不补0
                    formatted = f"{value:.2f}"
                    candidates.append({
                        'number': formatted,
                        'value': value,
                        'priority': 3,  # 较低优先级（无小数点，备用方案）
                        'original': num,
                        'is_3_start': num.startswith('3'),
                        'has_decimal': False,
                        'length': len(num)
                    })
            except:
                pass
        
        # 方法3: 提取带小数点的数字（通用格式，支持1-3位小数）- 降低阈值：不再限制必须以2或3开头
        # 注意：此方法已在方法1b中处理，这里可以跳过或作为备用
        
        # 方法4: 提取整数（无小数点，备用方案）- 降低阈值：不再限制必须以2或3开头
        # 这个方法优先级最低，只在找不到带小数点的数字时使用
        integer_pattern = r'\d{6,10}'  # 6-10位数字（降低阈值：从7位降到6位）
        integers = re.findall(integer_pattern, text_clean)
        for num in integers:
            try:
                if '.' not in num:  # 降低阈值：不再限制必须以2或3开头
                    # 忽略小数点，假设最后2位是小数（备用方案）
                    if len(num) >= 9:  # 9位或更多，取前7位整数，后2位小数
                        int_part = int(num[:7])
                        dec_part = int(num[7:9])
                    elif len(num) == 8:  # 8位数字，前6位整数，后2位小数（补0到7位整数）
                        int_part = int(num[:6]) * 10  # 补0
                        dec_part = int(num[6:8])
                    elif len(num) == 7:  # 7位数字，前5位整数，后2位小数（补0到7位整数）
                        int_part = int(num[:5]) * 100  # 补00
                        dec_part = int(num[5:7])
                    elif len(num) == 6:  # 6位数字，前4位整数，后2位小数（补000到7位整数）
                        int_part = int(num[:4]) * 1000  # 补000
                        dec_part = int(num[4:6])
                    else:
                        continue
                    
                    value = float(f"{int_part}.{dec_part}")
                    # 精准显示：保持原始格式，不补0
                    formatted = f"{value:.2f}"
                    candidates.append({
                        'number': formatted,
                        'value': value,
                        'priority': 4,  # 最低优先级（无小数点，备用方案）
                        'original': num,
                        'is_3_start': num.startswith('3'),
                        'has_decimal': False,
                        'length': len(num)
                    })
            except:
                pass
        
        # 方法5: 提取带逗号的数字（如 2,950,201.86 或 3,061,925.80）- 降低阈值：不再限制必须以2或3开头
        comma_pattern = r'\d+(?:,\d{3})*\.\d{1,2}'  # 任何数字 + 逗号分隔 + 小数点
        comma_numbers = re.findall(comma_pattern, text_clean)
        for num in comma_numbers:
            try:
                num_clean = num.replace(',', '')
                value = float(num_clean)
                # 精准显示：保持原始格式，不补0
                formatted = f"{value:.2f}"
                candidates.append({
                    'number': formatted,
                    'value': value,
                    'priority': 0 if num.startswith('3') else 1,  # 3开头优先级更高
                    'original': num,
                    'is_3_start': num.startswith('3'),
                        'has_decimal': True,
                        'length': len(num_clean)
                    })
            except:
                pass
        
        # 选择最佳候选
        if candidates:
            # 优先选择：1) 整数部分是7位的 2) 带小数点的 3) 优先级高的 4) 值最大的
            # 注意：'2'和'3'开头具有相同优先级，不优先选择'3'
            candidates.sort(key=lambda x: (
                x.get('int_digits', 0) != 7,  # 7位整数优先（最高优先级）
                not x.get('has_decimal', False),  # 带小数点的优先
                x['priority'],                     # 优先级
                -x['value']                        # 值（大的优先）
            ))
            best = candidates[0]
            
            # 验证最终结果：确保整数部分是7位
            try:
                final_value = float(best['number'])
                final_int = int(final_value)
                if 1000000 <= final_int <= 9999999:
                    return best['number']
                else:
                    # 如果不符合7位格式，尝试修正
                    if final_int >= 10000000:
                        # 8位或更多，去掉最后一位
                        corrected_int = final_int // 10
                        if 1000000 <= corrected_int <= 9999999:
                            corrected_value = float(f"{corrected_int}.{final_value % 1:.2f}".split('.')[1][:2])
                            return f"{corrected_value:.2f}"
                    elif final_int < 1000000:
                        # 少于7位，尝试在前面补一位
                        for prefix in ['2', '3', '4']:
                            try:
                                corrected_int = int(f"{prefix}{final_int}")
                                if 1000000 <= corrected_int <= 9999999:
                                    corrected_value = float(f"{corrected_int}.{final_value % 1:.2f}".split('.')[1][:2])
                                    return f"{corrected_value:.2f}"
                            except:
                                pass
            except:
                pass
            
            # 如果验证失败，返回最佳候选（即使不符合格式）
            return best['number']
        
        # 如果所有方法都失败，尝试提取最长的数字字符串（优先带小数点）
        # 方法6: 提取所有连续数字，优先选择带小数点的
        all_digits = re.findall(r'\d+\.\d+', text_clean)  # 优先匹配带小数点的
        if not all_digits:
            all_digits = re.findall(r'\d+', text_clean)  # 如果没有带小数点的，再匹配纯数字
        
        for digits in sorted(all_digits, key=len, reverse=True):  # 按长度降序
            # 降低阈值：不再限制必须以2或3开头，长度从7位降到6位
            if len(digits.replace('.', '')) >= 6:
                try:
                    # 如果包含小数点，直接转换
                    if '.' in digits:
                        value = float(digits)
                        # 精准显示：保持原始格式，不补0
                        formatted = f"{value:.2f}"
                        return formatted
                    else:
                        # 无小数点，假设最后2位是小数（备用方案）
                        if len(digits) >= 9:
                            int_part = int(digits[:7])
                            dec_part = int(digits[7:9])
                        elif len(digits) == 8:
                            int_part = int(digits[:6]) * 10  # 补0
                            dec_part = int(digits[6:8])
                        elif len(digits) == 7:
                            int_part = int(digits[:5]) * 100  # 补00
                            dec_part = int(digits[5:7])
                        elif len(digits) == 6:
                            int_part = int(digits[:4]) * 1000  # 补000
                            dec_part = int(digits[4:6])
                        else:
                            continue
                        
                        value = float(f"{int_part}.{dec_part}")
                        # 精准显示：保持原始格式，不补0
                        formatted = f"{value:.2f}"
                        return formatted
                except:
                    continue
        
        return None
    
    def _format_mega_number(self, number_str):
        """
        格式化数字为MEGA格式（******.**）- 降低阈值：不再限制必须以2或3开头
        """
        if not number_str:
            return None
        
        try:
            # 清理数字字符串
            num_clean = re.sub(r'[^\d.,]', '', str(number_str).strip())
            if not num_clean:
                return None
            
            # 转换为浮点数
            value = float(num_clean.replace(',', ''))
            
            # 精准显示：保持原始格式，不补0，只确保小数部分是2位
            formatted = f"{value:.2f}"
            return formatted
        except:
            pass
        
        return None
    
    def _fix_ocr_errors(self, text):
        """
        修复常见OCR错误字符（提高识别准确率）
        """
        if not text:
            return text
        
        # 常见OCR错误替换（针对数字识别）
        # 字母误识别为数字
        text = text.replace('O', '0').replace('o', '0').replace('Q', '0').replace('D', '0')
        text = text.replace('I', '1').replace('l', '1').replace('|', '1').replace('i', '1')
        text = text.replace('S', '5').replace('s', '5')
        text = text.replace('Z', '2').replace('z', '2')
        text = text.replace('B', '8').replace('b', '8')
        text = text.replace('G', '6').replace('g', '6')
        text = text.replace('T', '7').replace('t', '7')
        text = text.replace('A', '4').replace('a', '4')
        text = text.replace('E', '3').replace('e', '3')
        
        # 数字误识别
        text = text.replace('０', '0')  # 全角数字
        text = text.replace('１', '1')
        text = text.replace('２', '2')
        text = text.replace('３', '3')
        text = text.replace('４', '4')
        text = text.replace('５', '5')
        text = text.replace('６', '6')
        text = text.replace('７', '7')
        text = text.replace('８', '8')
        text = text.replace('９', '9')
        
        # 其他常见错误
        text = text.replace('，', '.')  # 中文逗号
        text = text.replace('。', '.')  # 中文句号
        
        return text
    
    def _fix_2_to_3_error(self, text):
        """
        修复第一个数字的错误（第一个数字只能是2、3或4）
        特别处理"3"被识别成"2"的问题
        """
        if not text:
            return text
        
        import re
        
        # 提取第一个数字字符
        first_char_match = re.match(r'^(\d)', text)
        if not first_char_match:
            return text
        
        first_digit = first_char_match.group(1)
        
        # 第一个数字只能是2、3或4
        valid_first_digits = ['2', '3', '4']
        
        if first_digit not in valid_first_digits:
            # 如果第一个数字不是2、3、4，尝试修正
            # 常见误识别：
            # 1 → 可能是2或3（1的上半部分缺失可能被识别成2或3）
            # 5 → 可能是3（5的上半部分可能被识别成3）
            # 6 → 可能是3或4
            # 7 → 可能是2或3
            # 8 → 可能是3或4
            # 9 → 可能是3或4
            # 0 → 可能是2或3
            
            corrections = {
                '0': '3',  # 0通常不会出现在第一位，可能是3
                '1': '3',  # 1可能是3的上半部分
                '5': '3',  # 5可能是3
                '6': '4',  # 6可能是4
                '7': '3',  # 7可能是3
                '8': '4',  # 8可能是4
                '9': '4',  # 9可能是4
            }
            
            if first_digit in corrections:
                corrected = corrections[first_digit]
                text = corrected + text[1:]
                if self.detection_count <= 5 or self.detection_count % 50 == 0:
                    print(f"[OCR修复] 第一个数字'{first_digit}'无效（只能是2/3/4），已修正为'{corrected}': {text}")
                    sys.stdout.flush()
        # 注意：'2'开头是有效的，不需要修正为'3'
        
        # 记录有效的第一个数字（用于后续修正）
        if first_char_match:
            final_first = text[0] if text else None
            if final_first in valid_first_digits:
                self.last_valid_first_digit = final_first
        
        return text
    
    def _validate_number_format(self, number_str):
        """
        验证数字格式（只验证格式，加速识别）
        """
        if not number_str:
            return False
        
        try:
            current_value = float(number_str)
            int_part = int(current_value)
            
            # 验证：确保整数部分是7位（1000000-9999999）
            if not (1000000 <= int_part <= 9999999):
                return False
            
            # 格式正确，接受
            return True
            
        except:
            return False
    
    def _validate_number_trend(self, number_str):
        """
        验证数字合理性（只过滤明显错误的识别结果）
        注意：下降或停止本身就是异常，需要检测，所以不应该拒绝
        只拒绝明显错误的OCR结果（比如识别到8位整数而不是7位，或者数值异常大/小）
        """
        if not number_str:
            return False
        
        try:
            current_value = float(number_str)
            int_part = int(current_value)
            
            # 验证1: 确保整数部分是7位（1000000-9999999）
            if not (1000000 <= int_part <= 9999999):
                if self.detection_count <= 5 or self.detection_count % 50 == 0:
                    print(f"[格式验证] 拒绝：整数部分不是7位: {int_part} (来自: {number_str})")
                    sys.stdout.flush()
                return False
            
            # 验证2: 如果还没有历史记录，接受任何符合格式的数字（第一次检测，更宽松）
            if self.max_valid_number is None:
                self.max_valid_number = current_value
                self.last_valid_number = current_value
                if self.detection_count <= 5:
                    print(f"[趋势验证] 首次检测到有效数字: {current_value:.2f}，已记录为基准值")
                    sys.stdout.flush()
                return True
            
            # 验证3: 如果当前数字比历史最大值大很多（>50%），可能是识别错误
            # 正常情况下数字上升是渐进的，不会突然大幅跳跃
            if current_value > self.max_valid_number:
                diff_percent = ((current_value - self.max_valid_number) / self.max_valid_number) * 100 if self.max_valid_number > 0 else 0
                # 如果突然上升超过50%，可能是识别错误（比如多识别了一位数字）
                if diff_percent > 50.0:
                    if self.detection_count <= 5 or self.detection_count % 50 == 0:
                        print(f"[趋势验证] 拒绝：异常大幅上升（可能是识别错误）: {current_value:.2f} (历史最大: {self.max_valid_number:.2f}, 上升: {diff_percent:.2f}%)")
                        sys.stdout.flush()
                    return False
                # 正常上升，更新最大值
                self.max_valid_number = current_value
                self.last_valid_number = current_value
                return True
            
            # 验证4: 如果当前数字下降，这是异常情况，需要检测，所以接受
            # 下降本身就是我们要检测的异常，不应该拒绝
            # 但如果下降幅度异常大（>50%），可能是识别错误
            if current_value < self.max_valid_number:
                diff_percent = ((self.max_valid_number - current_value) / self.max_valid_number) * 100 if self.max_valid_number > 0 else 0
                # 如果下降超过50%，可能是识别错误（比如少识别了一位数字）
                if diff_percent > 50.0:
                    if self.detection_count <= 5 or self.detection_count % 50 == 0:
                        print(f"[趋势验证] 拒绝：异常大幅下降（可能是识别错误）: {current_value:.2f} (历史最大: {self.max_valid_number:.2f}, 下降: {diff_percent:.2f}%)")
                        sys.stdout.flush()
                    return False
                # 正常下降（异常情况），接受（这是我们要检测的）
                self.last_valid_number = current_value
                return True
            
            # 验证5: 数字相同（停止），这也是异常情况，需要检测，所以接受
            self.last_valid_number = current_value
            return True
            
        except Exception as e:
            if self.detection_count <= 5 or self.detection_count % 50 == 0:
                print(f"[趋势验证] 验证失败: {e}")
                sys.stdout.flush()
            return False
    
    def run(self):
        """运行检测循环"""
        print("=" * 50)
        print("MEGA 💣 数字检测系统已启动")
        print("=" * 50)
        print(f"检测间隔: {self.check_interval}秒 ({int(self.check_interval * 1000)}ms)")
        print(f"警报模式: 数字停止{self.stop_alert_threshold}秒（1200ms）立即警报三声")
        if self.detection_region:
            print(f"检测区域: ({self.detection_region.x()}, {self.detection_region.y()}) {self.detection_region.width()}x{self.detection_region.height()}")
        else:
            print("检测区域: 全屏（未设置区域）")
        print("=" * 50)
        print()
        
        # 强制刷新输出
        sys.stdout.flush()
        
        print("[启动] 检测循环已开始运行...")
        sys.stdout.flush()
        
        while self.running:
            try:
                time_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                self.detection_count += 1
                
                # 检测MEGA数字
                mega_number = self.detect_mega_number()
                
                # 每100次检测输出一次状态（约0.5秒一次，5ms * 100 = 500ms）- 增加输出频率以便诊断
                if self.detection_count % 100 == 0:
                    if mega_number:
                        print(f"[{time_str}] [检测中] ✓ 当前数字: {mega_number} (检测次数: {self.detection_count})")
                    else:
                        print(f"[{time_str}] [检测中] ✗ 未检测到数字 (检测次数: {self.detection_count})")
                    sys.stdout.flush()
                
                # 前10次检测每次都输出，便于诊断
                if self.detection_count <= 10:
                    if mega_number:
                        print(f"[{time_str}] [调试] 检测到数字: {mega_number} (检测次数: {self.detection_count})")
                    else:
                        print(f"[{time_str}] [调试] 未检测到数字 (检测次数: {self.detection_count})")
                    sys.stdout.flush()
                
                if mega_number:
                    # 优化：只在数字变化时发送更新信号，避免重复更新
                    if mega_number != self.previous_mega_number:
                        # 立即发送数字更新信号（用于实时更新UI显示）
                        try:
                            # 直接emit，Qt信号槽机制会自动处理线程安全
                            # 立即发送信号，确保UI实时更新（Qt会自动使用QueuedConnection）
                            self.number_updated.emit(mega_number)
                        except:
                            pass
                    
                    # 检查数字停止跳动（停止1.2秒（1200ms）立即警报三声）
                    try:
                        curr_value = float(mega_number)
                        
                        if self.last_stable_number is not None:
                            prev_value = self.last_stable_number
                            
                            # 触发条件：整数部分相同（忽略小数点）- 只比较整数部分
                            curr_int = int(curr_value)
                            prev_int = int(prev_value)
                            
                            if curr_int == prev_int:  # 整数部分相同（停止跳动）
                                # 记录停止开始时间（第一次检测到停止时）
                                if self.last_stable_time is None:
                                    self.last_stable_time = time.time()  # 记录精确时间戳
                                    self.same_number_count = 1
                                else:
                                    self.same_number_count += 1
                                
                                # 使用实际时间戳计算停止时间（精确，不受检测间隔影响）
                                current_time = time.time()
                                stopped_time = current_time - self.last_stable_time
                                
                                # 重点：只要停止时间 >= 1.2秒（1200ms），立即触发警报（精确触发）
                                if stopped_time >= self.stop_alert_threshold:
                                    # 立即触发警报（确保精确在1.2秒时触发）
                                    if self.alert_enabled:
                                        print(f"[{time_str}] [MEGA警报] ⚠️⚠️⚠️ MEGA 💣数字整数部分停止{self.stop_alert_threshold}秒！立即警报三声！")
                                        print(f"[{time_str}] [MEGA警报] 当前数字: {curr_value:.2f} (整数部分: {curr_int}, 停止时间: {stopped_time:.3f}秒)")
                                        # 触发警报（drop_amount=0表示停止跳动，show_alert会播放三声）
                                        self.alert_triggered.emit(time_str, curr_value, curr_value, 0.0)
                                        # 发送触发时间
                                        self.number_updated.emit(f"{mega_number}|{time_str}")
                                        # 重置状态，避免重复警报
                                        self.same_number_count = 0
                                        self.last_stable_time = None
                                else:
                                    # 还未到1秒，显示倒计时
                                    remaining_time = self.stop_alert_threshold - stopped_time
                                    self.number_updated.emit(f"{mega_number}|停止{stopped_time:.2f}秒|剩余{remaining_time:.2f}秒")
                            else:
                                # 整数部分变化，重置状态
                                self.same_number_count = 0
                                self.last_stable_time = None
                                self.last_stable_number = curr_value
                                # 发送数字变化信号
                                self.number_updated.emit(mega_number)
                        else:
                            # 第一次检测到数字，记录为稳定数字
                            print(f"[{time_str}] [MEGA] 首次检测到数字: {curr_value:.2f}，已记录为基准值")
                            sys.stdout.flush()
                            self.last_stable_number = curr_value
                            self.same_number_count = 0
                            self.last_stable_time = None  # 重置停止时间
                        
                        # 更新上一次的MEGA数字（用于兼容其他逻辑）
                        self.previous_mega_number = mega_number
                    except (ValueError, TypeError) as e:
                        # 只在调试模式输出错误
                        if self.debug_mode:
                            print(f"[{time_str}] [MEGA] 数值转换失败: {e}")
                        # 如果转换失败，重置计数器
                        self.same_number_count = 0
                        self.last_stable_number = None
                        self.last_stable_time = None
                
                # 等待下次检测（最小1ms，确保不会卡死）
                sleep_ms = max(1, int(self.check_interval * 1000))
                self.msleep(sleep_ms)
                
            except Exception as e:
                print(f"[错误] 检测循环异常: {e}")
                import traceback
                traceback.print_exc()
                sys.stdout.flush()
                self.msleep(1000)
        
        print("MEGA 💣 检测系统已停止")
        sys.stdout.flush()


class MegaBombMainWindow(QMainWindow):
    """MEGA 💣 检测主窗口"""
    
    def __init__(self):
        super().__init__()
        self.detector = None
        self.alert_sound_enabled = True
        self.detection_region = None  # 检测区域
        # 使用脚本所在目录的配置文件（可移植）
        script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
        self.config_file = os.path.join(script_dir, "mega_detection_config.json")  # 配置文件
        self.region_overlay = None  # 区域覆盖层
        self.log_window = None  # 日志窗口（不使用）
        self.alert_time_fixed = False  # 警报时间是否已固定
        self.last_integer_part = None  # 上次数字的整数部分（用于检测整数部分变化）
        self.alert_history = []  # 警报记录列表，每个元素为 (timestamp, value) 元组，记录所有警报
        # Telegram 配置
        self.telegram_enabled = False
        self.telegram_bot_token = ""
        self.telegram_chat_id = ""
        # 当前警报信息（用于停止时发送）
        self.current_alert_info = None  # (序号, 开始时间, 数字值)
        self.load_config()  # 加载保存的区域
        self.init_ui()
        # 不创建日志窗口，使用控制台窗口
        # 区域锁定后不显示框（已优化）
        # if self.detection_region:
        #     self.show_region_overlay()
        
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("MEGA 💣 Number Detection System")
        
        # 获取屏幕尺寸
        screen = QApplication.primaryScreen()
        screen_geometry = screen.geometry()
        screen_width = screen_geometry.width()
        screen_height = screen_geometry.height()
        
        # 窗口尺寸（固定大小）
        window_width = 343
        window_height = 315
        
        # 使用保存的位置，如果没有则使用默认位置（左下角）
        if hasattr(self, 'saved_window_pos') and self.saved_window_pos:
            x, y = self.saved_window_pos
            # 验证位置是否在屏幕范围内
            if x < 0 or y < 0 or x > screen_width or y > screen_height:
                # 位置无效，使用默认位置
                margin = 20
                x = margin
                y = screen_height - window_height - margin
        else:
            # 计算左下角位置（留出一些边距）
            margin = 20
            x = margin
            y = screen_height - window_height - margin
        
        # 设置窗口位置和大小（可调整）
        self.setGeometry(x, y, window_width, window_height)
        # 设置最小尺寸，允许用户调整窗口大小
        self.setMinimumSize(300, 200)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建布局
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        # 状态标签（隐藏，不显示坐标信息）
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #00ff00;")
        self.status_label.hide()  # 隐藏状态标签
        
        # 当前数字显示（放大字体，更醒目）
        self.number_label = QLabel("")
        self.number_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.number_label.setStyleSheet("font-size: 32px; font-weight: bold; color: #00ff00;")
        layout.addWidget(self.number_label)  # 显示数字标签
        
        # 添加间距（紧凑）
        layout.addSpacing(8)
        
        # 按钮布局：并排显示
        button_layout = QHBoxLayout()
        button_layout.setSpacing(6)
        
        # 停止检测按钮 - 初始状态为"Start"（优化绿色）
        self.stop_detection_btn = GradientButton(
            "Start",
            QColor(50, 255, 50),   # 更亮的绿色文字
            QColor(0, 200, 100)    # 更鲜艳的绿色发光边框
        )
        self.stop_detection_btn.setMinimumWidth(100)
        self.stop_detection_btn.clicked.connect(self.toggle_detection)
        button_layout.addWidget(self.stop_detection_btn)
        
        # 选择区域按钮 - 优化颜色搭配，更美观
        self.select_region_btn = GradientButton(
            "Select",
            QColor(255, 215, 0),   # 更亮的金黄色文字
            QColor(138, 43, 226)   # 更鲜艳的蓝紫色发光边框
        )
        self.select_region_btn.setMinimumWidth(100)
        self.select_region_btn.clicked.connect(self.select_region)
        button_layout.addWidget(self.select_region_btn)
        
        layout.addLayout(button_layout)
        
        # 添加间距
        layout.addSpacing(6)
        
        # Telegram 配置区域（放在select按钮下，靠右对齐，紧凑布局）
        telegram_container_layout = QHBoxLayout()
        telegram_container_layout.addStretch()  # 左侧弹性空间，使内容靠右
        
        # 所有元素放在一行，节省空间
        telegram_layout = QHBoxLayout()
        telegram_layout.setSpacing(4)
        telegram_layout.addStretch()  # 左侧弹性空间
        
        # Telegram 开关
        self.telegram_checkbox = QCheckBox("Telegram")
        self.telegram_checkbox.setChecked(self.telegram_enabled)
        self.telegram_checkbox.setStyleSheet("font-size: 10px; color: #ffffff;")
        self.telegram_checkbox.stateChanged.connect(self.on_telegram_enabled_changed)
        telegram_layout.addWidget(self.telegram_checkbox)
        
        # Bot Token 输入框
        bot_token_label = QLabel("Token:")
        bot_token_label.setStyleSheet("font-size: 9px; color: #aaaaaa;")
        bot_token_label.setMinimumWidth(40)
        self.telegram_bot_token_input = QLineEdit()
        self.telegram_bot_token_input.setText(self.telegram_bot_token)
        self.telegram_bot_token_input.setPlaceholderText("Bot Token")
        self.telegram_bot_token_input.setStyleSheet("font-size: 9px; padding: 2px;")
        self.telegram_bot_token_input.setMaximumWidth(120)
        self.telegram_bot_token_input.textChanged.connect(self.on_telegram_config_changed)
        telegram_layout.addWidget(bot_token_label)
        telegram_layout.addWidget(self.telegram_bot_token_input)
        
        # Chat ID 输入框
        chat_id_label = QLabel("Chat:")
        chat_id_label.setStyleSheet("font-size: 9px; color: #aaaaaa;")
        chat_id_label.setMinimumWidth(35)
        self.telegram_chat_id_input = QLineEdit()
        self.telegram_chat_id_input.setText(self.telegram_chat_id)
        self.telegram_chat_id_input.setPlaceholderText("Chat ID")
        self.telegram_chat_id_input.setStyleSheet("font-size: 9px; padding: 2px;")
        self.telegram_chat_id_input.setMaximumWidth(100)
        self.telegram_chat_id_input.textChanged.connect(self.on_telegram_config_changed)
        telegram_layout.addWidget(chat_id_label)
        telegram_layout.addWidget(self.telegram_chat_id_input)
        
        telegram_container_layout.addLayout(telegram_layout)
        layout.addLayout(telegram_container_layout)
        
        # 添加间距
        layout.addSpacing(4)
        
        # 手动发送消息区域
        send_message_layout = QHBoxLayout()
        send_message_layout.setSpacing(4)
        
        self.manual_message_input = QLineEdit()
        self.manual_message_input.setPlaceholderText("输入要发送的消息...")
        self.manual_message_input.setStyleSheet("font-size: 10px; padding: 3px;")
        self.manual_message_input.returnPressed.connect(self.send_manual_message)  # 按回车发送
        send_message_layout.addWidget(self.manual_message_input)
        
        self.send_message_btn = QPushButton("发送")
        self.send_message_btn.setStyleSheet("""
            QPushButton {
                font-size: 10px;
                padding: 3px 10px;
                background-color: #2a2a2a;
                border: 1px solid #555555;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #3a3a3a;
                border: 1px solid #777777;
            }
            QPushButton:pressed {
                background-color: #1a1a1a;
            }
        """)
        self.send_message_btn.setMaximumWidth(60)
        self.send_message_btn.clicked.connect(self.send_manual_message)
        send_message_layout.addWidget(self.send_message_btn)
        
        layout.addLayout(send_message_layout)
        
        # 添加间距
        layout.addSpacing(4)
        
        # 时间记录显示区域
        self.alert_history_label = QLabel("警报记录:")
        self.alert_history_label.setStyleSheet("font-size: 12px; font-weight: bold; color: #888888;")
        layout.addWidget(self.alert_history_label)
        
        # 时间记录文本框（只读，滚动显示）
        self.alert_history_text = QTextEdit()
        self.alert_history_text.setReadOnly(True)
        self.alert_history_text.setMaximumHeight(100)  # 限制高度
        self.alert_history_text.setStyleSheet("""
            QTextEdit {
                background-color: #0a0a0a;
                border: 1px solid #333333;
                color: #ffff00;
                font-size: 12px;
                font-family: 'Consolas', 'Courier New', monospace;
                padding: 5px;
            }
        """)
        layout.addWidget(self.alert_history_text)
        
        # 设置窗口样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1a1a1a;
            }
            QLabel {
                color: #ffffff;
            }
        """)
        
        # 显示区域状态
        if self.detection_region:
            self.status_label.setText(f"检测区域已设置: {self.detection_region.width()}x{self.detection_region.height()}")
    
    def on_telegram_enabled_changed(self, state):
        """Telegram 开关状态改变"""
        self.telegram_enabled = (state == Qt.CheckState.Checked.value)
        self.save_config()
        print(f"[Telegram] 通知已{'启用' if self.telegram_enabled else '禁用'}")
    
    def on_telegram_config_changed(self):
        """Telegram 配置改变"""
        self.telegram_bot_token = self.telegram_bot_token_input.text().strip()
        self.telegram_chat_id = self.telegram_chat_id_input.text().strip()
        self.save_config()
    
    def send_manual_message(self):
        """发送手动输入的消息到 Telegram"""
        message = self.manual_message_input.text().strip()
        if not message:
            return
        
        if not self.telegram_enabled:
            QMessageBox.warning(self, "Warning", "请先启用 Telegram 通知")
            return
        
        if not self.telegram_bot_token or not self.telegram_chat_id:
            QMessageBox.warning(self, "Warning", "请先配置 Bot Token 和 Chat ID")
            return
        
        # 自动添加重要信息前缀
        formatted_message = f"⚠️ Important Notice ⚠️\n\n{message}"
        
        # 发送消息
        self.send_telegram_message(formatted_message)
        
        # 清空输入框
        self.manual_message_input.clear()
        
        print(f"[Telegram] 手动发送消息: {formatted_message}")
    
    def _get_alert_groups(self):
        """获取警报分组（用于计算序号，仅按时间分组）"""
        if not self.alert_history:
            return []
        
        groups = []
        for i, record in enumerate(self.alert_history):
            ts, val = record
            if val is None or val == 0.0:
                try:
                    label_text = self.number_label.text()
                    number_match = re.search(r'(\d+\.\d+)', label_text)
                    if number_match:
                        val = float(number_match.group(1))
                except:
                    val = 0.0
            
            record_time = self._timestamp_to_datetime(ts)
            if record_time is None:
                record_time = datetime.now()
            
            found_group = False
            for group in groups:
                group_start_time, group_value = group
                # 仅按时间分组，不考虑数值
                if record_time - group_start_time < timedelta(minutes=20):
                    found_group = True
                    break
            
            if not found_group:
                # 创建新组，使用第一条记录的数值（第一次停顿的数字）
                groups.append([record_time, val])
        
        return groups
    
    def _send_telegram_stop_message(self):
        """发送 Telegram 停止消息"""
        if self.current_alert_info is None:
            return
        
        try:
            # 获取当前时间作为结束时间
            end_time = datetime.now()
            end_time_str = self._format_time_12h(end_time.strftime("%H:%M:%S.%f")[:-3])
            
            # 计算总时长
            start_time = self._timestamp_to_datetime(self.current_alert_info['start_time'])
            if start_time is None:
                start_time = datetime.now()
            
            duration_seconds = (end_time - start_time).total_seconds()
            duration_str = self._format_duration(duration_seconds)
            minutes = int(duration_seconds // 60)
            seconds = int(duration_seconds % 60)
            
            # 构建消息
            message = (
                f"✅ Alarm Stopped\n\n"
                f"Sequence: {self.current_alert_info['ordinal']}\n\n"
                f"Duration: {duration_str} ({minutes}m {seconds}s)\n\n"
                f"Start Time: {self.current_alert_info['start_time_str']}\n\n"
                f"End Time: {end_time_str}"
            )
            
            self.send_telegram_message(message)
        except Exception as e:
            print(f"[Telegram] 发送停止消息失败: {e}")
    
    def send_telegram_message(self, message):
        """发送 Telegram 消息（异步，不阻塞主程序）"""
        if not self.telegram_enabled or not self.telegram_bot_token or not self.telegram_chat_id:
            return
        
        def send():
            try:
                url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
                payload = {
                    'chat_id': self.telegram_chat_id,
                    'text': message,
                    'parse_mode': 'HTML'
                }
                # 重试机制：最多重试3次，每次间隔1秒
                for attempt in range(3):
                    try:
                        response = requests.post(url, json=payload, timeout=5)
                        if response.status_code == 200:
                            result = response.json()
                            if result.get('ok'):
                                print(f"[Telegram] 消息发送成功")
                                return
                            else:
                                print(f"[Telegram] 发送失败: {result.get('description', '未知错误')}")
                        else:
                            print(f"[Telegram] HTTP错误: {response.status_code}")
                    except requests.exceptions.Timeout:
                        print(f"[Telegram] 请求超时 (尝试 {attempt + 1}/3)")
                    except requests.exceptions.RequestException as e:
                        print(f"[Telegram] 网络错误 (尝试 {attempt + 1}/3): {e}")
                    
                    if attempt < 2:  # 不是最后一次尝试
                        time.sleep(1)  # 等待1秒后重试
                
                print(f"[Telegram] 消息发送失败，已重试3次")
            except Exception as e:
                print(f"[Telegram] 发送消息异常: {e}")
        
        # 在后台线程中发送，不阻塞主程序
        thread = threading.Thread(target=send, daemon=True)
        thread.start()
    
    def load_config(self):
        """加载保存的配置"""
        self.saved_window_pos = None  # 保存的窗口位置
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    if 'detection_region' in config:
                        region = config['detection_region']
                        self.detection_region = QRect(
                            region['x'], region['y'], 
                            region['width'], region['height']
                        )
                        print(f"[配置] 已加载保存的检测区域: {self.detection_region}")
                    # 加载窗口位置
                    if 'window_position' in config:
                        pos = config['window_position']
                        self.saved_window_pos = (pos['x'], pos['y'])
                        print(f"[配置] 已加载保存的窗口位置: ({pos['x']}, {pos['y']})")
                    # 加载 Telegram 配置
                    if 'telegram' in config:
                        telegram_config = config['telegram']
                        self.telegram_enabled = telegram_config.get('enabled', False)
                        self.telegram_bot_token = telegram_config.get('bot_token', '')
                        self.telegram_chat_id = telegram_config.get('chat_id', '')
                        print(f"[配置] Telegram 通知: {'已启用' if self.telegram_enabled else '已禁用'}")
        except Exception as e:
            print(f"[配置] 加载配置失败: {e}")
    
    def save_config(self):
        """保存配置"""
        try:
            config = {}
            if self.detection_region:
                config['detection_region'] = {
                    'x': self.detection_region.x(),
                    'y': self.detection_region.y(),
                    'width': self.detection_region.width(),
                    'height': self.detection_region.height()
                }
            # 保存窗口位置
            window_pos = self.geometry()
            config['window_position'] = {
                'x': window_pos.x(),
                'y': window_pos.y()
            }
            # 保存 Telegram 配置
            config['telegram'] = {
                'enabled': self.telegram_enabled,
                'bot_token': self.telegram_bot_token,
                'chat_id': self.telegram_chat_id
            }
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            print(f"[配置] 已保存配置（检测区域、窗口位置和Telegram设置）")
        except Exception as e:
            print(f"[配置] 保存配置失败: {e}")
    
    def init_log_window(self):
        """初始化日志窗口（小窗口，放在屏幕右边）"""
        # 获取屏幕尺寸
        screen = QApplication.primaryScreen()
        screen_geometry = screen.geometry()
        screen_width = screen_geometry.width()
        screen_height = screen_geometry.height()
        
        # 创建日志窗口
        self.log_window = QMainWindow(self)
        self.log_window.setWindowTitle("Log")
        self.log_window.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        
        # 日志窗口尺寸（最小化）
        log_width = 300
        log_height = 150
        
        # 计算右边位置（垂直居中，靠右）
        margin = 20
        x = screen_width - log_width - margin
        y = (screen_height - log_height) // 2  # 垂直居中
        
        self.log_window.setGeometry(x, y, log_width, log_height)
        
        # 创建日志文本区域
        log_text = QTextEdit()
        log_text.setReadOnly(True)
        log_text.setStyleSheet("""
            QTextEdit {
                background-color: #0a0a0a;
                color: #00ff00;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                border: 1px solid #333333;
            }
        """)
        
        self.log_window.setCentralWidget(log_text)
        self.log_text_widget = log_text
        
        # 保存原始stdout并重定向到日志窗口
        self.original_stdout = sys.stdout
        sys.stdout = LogWriter(log_text)
        
        self.log_window.show()
    
    def select_region(self):
        """选择检测区域"""
        # 如果检测正在运行，先停止检测
        if self.detector and self.detector.isRunning():
            self.detector.running = False
            if self.detector.isRunning():
                self.detector.wait(1000)  # 等待检测停止
            print("[操作] 已自动停止检测以便选择区域")
        
        # 创建区域选择器
        selector = RegionSelector(self)
        selector.region_selected.connect(self.on_region_selected)
        selector.show()
        print("[操作] 请拖拽鼠标选择MEGA数字区域...")
    
    def on_region_selected(self, region):
        """区域选择完成"""
        self.detection_region = region
        self.save_config()
        print(f"[操作] 区域选择完成: {region.x()}, {region.y()}, {region.width()}x{region.height()}")
        
        # 区域锁定后不显示框（已优化）
        # self.show_region_overlay()
        
        # 区域锁定后自动启动检测
        if self.detector:
            # 如果检测器正在运行，先停止
            if self.detector.isRunning():
                self.detector.running = False
                if self.detector.isRunning():
                    self.detector.wait(2000)  # 等待最多2秒
            
            # 重置起始值，使用当前检测到的数值作为起始值
            self.detector.previous_mega_number = None
            self.detector.last_stable_number = None
            self.detector.same_number_count = 0
            print("[操作] 已重置检测状态，将以当前检测到的数值作为起始值")
            
            # 更新检测区域
            self.detector.detection_region = self.detection_region
            self.detector.running = True
            
            # 启动检测
            if not self.detector.isRunning():
                self.detector.start()
                print(f"[启动] 检测线程已自动启动，检测区域: ({self.detection_region.x()}, {self.detection_region.y()}) {self.detection_region.width()}x{self.detection_region.height()}")
            else:
                print(f"[启动] 检测线程已在运行，更新检测区域: ({self.detection_region.x()}, {self.detection_region.y()}) {self.detection_region.width()}x{self.detection_region.height()}")
            
            sys.stdout.flush()
            
            # 更新UI状态
            self.status_label.setText("Detection Running...")
            self.status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #00ff00;")
            self.stop_detection_btn.setText("Stop")
            self.stop_detection_btn.text_color = QColor(255, 100, 100)  # 红色文字
            self.stop_detection_btn.glow_color = QColor(255, 150, 50)   # 橙色发光边框
            self.stop_detection_btn.update()
            print("[操作] 区域锁定后已自动启动检测系统")
            sys.stdout.flush()
    
    def show_region_overlay(self):
        """显示区域覆盖层（已隐藏，不显示绿色框）"""
        # 不显示区域覆盖层，保持隐藏状态
        if not self.detection_region:
            return
        
        try:
            # 先隐藏旧的覆盖层（如果存在）
            self.hide_region_overlay()
            
            # 不再创建和显示覆盖层，保持隐藏
            # 区域仍然会被检测，只是不显示绿色框
            print(f"[显示] 区域已设置（框已隐藏）: ({self.detection_region.x()}, {self.detection_region.y()}) {self.detection_region.width()}x{self.detection_region.height()}")
        except Exception as e:
            print(f"[错误] 设置区域失败: {e}")
    
    def hide_region_overlay(self):
        """隐藏区域覆盖层"""
        if self.region_overlay:
            try:
                self.region_overlay.hide()
                self.region_overlay = None
            except:
                pass
        
    def stop_alert(self):
        """停止警报"""
        if self.detector:
            self.detector.alert_enabled = False
            self.status_label.setText("Alert Stopped")
            self.status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffaa00;")
            print("[操作] 用户手动停止警报")
            
            # 关闭当前警报对话框
            if self.alert_dialog:
                try:
                    self.alert_dialog.close()
                    self.alert_dialog = None
                except:
                    pass
            
            # 停止警报音（如果正在播放）
            self.alert_sound_enabled = False
            
            # 3秒后自动恢复警报
            QTimer.singleShot(3000, self.resume_alert)
    
    def resume_alert(self):
        """恢复警报"""
        if self.detector:
            self.detector.alert_enabled = True
            self.alert_sound_enabled = True
            self.status_label.setText("Detection Running...")
            self.status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #00ff00;")
            print("[操作] 警报已自动恢复")
    
    def toggle_detection(self):
        """切换检测状态（停止/启动）"""
        if not self.detector:
            return
        
        if self.detector.isRunning():
            # 停止检测
            self.detector.running = False
            if self.detector.isRunning():
                self.detector.wait(2000)  # 等待最多2秒
            self.status_label.setText("Detection Stopped (You can re-select region or restart)")
            self.status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffaa00;")
            self.stop_detection_btn.setText("Start")
            self.stop_detection_btn.text_color = QColor(100, 255, 100)  # 绿色文字
            self.stop_detection_btn.glow_color = QColor(50, 200, 100)   # 绿色发光边框
            self.stop_detection_btn.update()
            print("[操作] 用户停止检测系统（窗口保持打开，可以重新选择区域）")
        else:
            # 启动检测
            if not self.detection_region:
                QMessageBox.warning(
                    self, 
                    "Warning", 
                    "Please select detection region first!\n\nClick 'Select Region' button to select region."
                )
                return
            
            # 重置起始值，使用当前检测到的数值作为起始值
            self.detector.previous_mega_number = None
            self.detector.last_stable_number = None
            self.detector.same_number_count = 0
            print("[操作] 已重置检测状态，将以当前检测到的数值作为起始值")
            
            # 更新检测区域
            self.detector.detection_region = self.detection_region
            self.detector.running = True
            
            # 确保检测器启动
            if not self.detector.isRunning():
                self.detector.start()
                print(f"[启动] 检测线程已启动，检测区域: ({self.detection_region.x()}, {self.detection_region.y()}) {self.detection_region.width()}x{self.detection_region.height()}")
            else:
                print(f"[启动] 检测线程已在运行，更新检测区域: ({self.detection_region.x()}, {self.detection_region.y()}) {self.detection_region.width()}x{self.detection_region.height()}")
            
            sys.stdout.flush()
            
            self.status_label.setText("Detection Running...")
            self.status_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #00ff00;")
            self.stop_detection_btn.setText("Stop")
            self.stop_detection_btn.text_color = QColor(255, 100, 100)  # 红色文字
            self.stop_detection_btn.glow_color = QColor(255, 150, 50)   # 橙色发光边框
            self.stop_detection_btn.update()
            print("[操作] 用户启动检测系统")
            sys.stdout.flush()
    
    def stop_detection(self):
        """停止检测（保留此方法以兼容）"""
        self.toggle_detection()
    
    def update_number_display(self, number):
        """更新数字显示和触发条件时间"""
        if number:
            # 检查数字的整数部分是否变化，如果变化则重置警报时间固定标志
            try:
                # 提取数字部分（可能包含|分隔符）
                display_number = number.split('|')[0] if '|' in number else number
                num_value = float(display_number)
                current_int = int(num_value)
                # 如果整数部分变化，重置警报时间固定标志，允许下次警报时更新
                if self.last_integer_part is not None and current_int != self.last_integer_part:
                    self.alert_time_fixed = False
                    # 数字变化，发送 Telegram 停止消息
                    if self.current_alert_info is not None:
                        self._send_telegram_stop_message()
                        self.current_alert_info = None  # 清空当前警报信息
                self.last_integer_part = current_int
            except:
                pass
            
            # 检查是否包含触发条件信息（格式：数字|信息）
            if '|' in number:
                parts = number.split('|')
                display_number = parts[0]
                trigger_info = parts[1] if len(parts) > 1 else ""
                
                # 精准显示数字，不补0（保持原始格式）
                try:
                    num_value = float(display_number)
                    # 只格式化小数部分为2位，整数部分保持原样
                    formatted_number = f"{num_value:.2f}"
                except:
                    formatted_number = display_number
                
                # 立即更新数字显示（优化：快速更新）
                self.number_label.setText(formatted_number)
                self.number_label.repaint()  # 强制立即重绘，确保实时显示
                
                # 更新触发条件时间显示（如果警报时间未固定）
                if not self.alert_time_fixed:
                    if trigger_info:
                        # 检查是否是触发时间（格式：HH:MM:SS.mmm 或 HH:MM:SS）
                        if ":" in trigger_info and ("停止" not in trigger_info and "剩余" not in trigger_info and "数字变化" not in trigger_info):
                            # 这是触发时间，显示并固定
                            try:
                                # 解析时间（格式：HH:MM:SS.mmm）
                                time_parts = trigger_info.split('.')[0] if '.' in trigger_info else trigger_info
                                time_parts = time_parts.strip()
                                parts = time_parts.split(':')
                                if len(parts) >= 3:
                                    hour = int(parts[0])
                                    minute = int(parts[1])
                                    second = int(parts[2])
                                    # 24小时制，但显示AM/PM
                                    if hour < 12:
                                        am_pm = "AM"
                                    else:
                                        am_pm = "PM"
                                    # 保持24小时制显示（不再显示alert_time_label）
                                    # 标记为已固定
                                    self.alert_time_fixed = True
                            except:
                                pass
                        elif "停止" in trigger_info and "剩余" in trigger_info:
                            # 不显示停止时间和剩余时间（隐藏状态文字）
                            # 但不清空已固定的警报时间
                            pass
                        elif "数字变化" in trigger_info:
                            # 数字变化，不显示状态文字
                            # 但不清空已固定的警报时间
                            pass
                        else:
                            # 其他状态，不显示
                            # 但不清空已固定的警报时间
                            pass
                    # 如果没有触发信息，且警报时间未固定，才清空（不再使用alert_time_label）
                    elif not self.alert_time_fixed:
                        pass
            else:
                # 只有数字，没有触发条件信息
                # 精准显示数字，不补0（保持原始格式）
                try:
                    num_value = float(number)
                    # 只格式化小数部分为2位，整数部分保持原样
                    formatted_number = f"{num_value:.2f}"
                except:
                    formatted_number = number
                self.number_label.setText(formatted_number)
                self.number_label.repaint()  # 强制立即重绘，确保实时显示
                # 如果警报时间未固定，才清空（不再使用alert_time_label）
                if not self.alert_time_fixed:
                    pass
        else:
            self.number_label.setText("")  # 无数字时不显示
            self.number_label.repaint()  # 强制立即重绘
            # 如果警报时间未固定，才清空（不再使用alert_time_label）
            if not self.alert_time_fixed:
                pass
    
    def _format_ordinal(self, n):
        """格式化序号（1st, 2nd, 3rd, 4th...）"""
        if 10 <= n % 100 <= 20:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        return f"{n}{suffix}"
    
    def _format_time_12h(self, timestamp):
        """格式化时间为24小时制（日期 + HH:MM:SS）"""
        try:
            # 解析timestamp（格式：HH:MM:SS.mmm）
            time_parts = timestamp.split('.')[0]  # 去掉毫秒部分
            hour, minute, second = map(int, time_parts.split(':'))
            
            # 获取当前日期
            today = date.today()
            date_str = today.strftime("%Y-%m-%d")  # 格式：2024-01-15
            
            # 使用24小时制格式
            return f"{date_str} {hour:02d}:{minute:02d}:{second:02d}"
        except:
            return timestamp
    
    def _timestamp_to_datetime(self, timestamp):
        """将时间戳字符串转换为datetime对象"""
        try:
            # 解析timestamp（格式：HH:MM:SS.mmm）
            time_parts = timestamp.split('.')[0]  # 去掉毫秒部分
            hour, minute, second = map(int, time_parts.split(':'))
            # 获取当前日期
            today = date.today()
            return datetime.combine(today, datetime.min.time().replace(hour=hour, minute=minute, second=second))
        except:
            return None
    
    def _format_duration(self, seconds):
        """格式化时长为 分钟:秒 格式（如 3:56）"""
        total_seconds = int(seconds)
        minutes = total_seconds // 60
        secs = total_seconds % 60
        return f"{minutes}:{secs:02d}"
    
    def _update_alert_history(self, timestamp, current_value):
        """更新警报时间记录（20分钟内统计总时长）"""
        
        # 确保 current_value 是有效的浮点数
        try:
            if current_value is None or current_value == 0.0:
                # 尝试从 number_label 获取当前值
                try:
                    label_text = self.number_label.text()
                    # 提取数字（可能包含其他文本）
                    number_match = re.search(r'(\d+\.\d+)', label_text)
                    if number_match:
                        current_value = float(number_match.group(1))
                    else:
                        current_value = 0.0
                except:
                    current_value = 0.0
            else:
                current_value = float(current_value)
        except:
            current_value = 0.0
        
        # 将时间戳转换为datetime对象（如果失败，使用当前时间作为备用）
        current_time = self._timestamp_to_datetime(timestamp)
        if current_time is None:
            # 时间戳解析失败，使用当前时间作为备用
            print(f"[警告] 时间戳解析失败: {timestamp}，使用当前时间作为备用")
            current_time = datetime.now()
            # 更新timestamp为格式化的当前时间
            timestamp = current_time.strftime("%H:%M:%S.%f")[:-3]
        
        # 每次警报都添加到历史记录（确保总是添加，即使时间戳解析失败）
        self.alert_history.append((timestamp, current_value))
        print(f"[警报记录] 已添加第 {len(self.alert_history)} 条记录: {timestamp} {current_value:.2f}")
        
        # 按20分钟分组统计总时长并格式化显示
        history_text = ""
        groups = []  # 存储分组：[(开始时间, 结束时间, 数值, 次数, 第一条记录的索引)]
        
        for i, record in enumerate(self.alert_history):
            ts, val = record
            # 如果值为0或None，尝试从number_label获取
            if val is None or val == 0.0:
                try:
                    label_text = self.number_label.text()
                    number_match = re.search(r'(\d+\.\d+)', label_text)
                    if number_match:
                        val = float(number_match.group(1))
                except:
                    val = 0.0
            
            record_time = self._timestamp_to_datetime(ts)
            if record_time is None:
                # 时间戳解析失败，使用当前时间作为备用（确保记录不会被跳过）
                print(f"[警告] 历史记录时间戳解析失败: {ts}，使用当前时间作为备用")
                record_time = datetime.now()
            
            # 查找是否属于某个20分钟组（仅按时间分组，不考虑数值）
            found_group = False
            for group in groups:
                group_start_time, group_end_time, group_value, group_count, group_first_idx = group
                # 检查是否在20分钟内（从组的第一条记录开始计算）
                if record_time - group_start_time < timedelta(minutes=20):
                    # 属于这个组，增加次数（仅按时间分组，不考虑数值）
                    group[3] += 1  # 增加次数
                    # 检查下一条记录是否还属于这个组
                    is_last_in_group = False
                    if i + 1 < len(self.alert_history):
                        next_ts, next_val = self.alert_history[i + 1]
                        next_record_time = self._timestamp_to_datetime(next_ts)
                        if next_record_time is None:
                            next_record_time = datetime.now()
                        
                        # 如果下一条记录时间超过20分钟，则当前记录是结束时间
                        if next_record_time - group_start_time >= timedelta(minutes=20):
                            is_last_in_group = True
                    else:
                        # 这是最后一条记录，使用它作为结束时间
                        is_last_in_group = True
                    
                    # 如果是组内的最后一条记录，使用它作为结束时间
                    if is_last_in_group:
                        group[1] = record_time  # 使用当前记录的时间作为结束时间（警报停止时间）
                    
                    found_group = True
                    break
            
            # 如果不属于任何组，创建新组（使用第一条记录的数值）
            if not found_group:
                groups.append([record_time, record_time, val, 1, i])
        
        # 格式化显示：日期 时间 数值/总时长
        for group_idx, (group_start_time, group_end_time, group_value, group_count, group_first_idx) in enumerate(groups, 1):
            # 获取第一条记录的时间和数值用于格式化
            first_timestamp, first_value = self.alert_history[group_first_idx]
            time_str = self._format_time_12h(first_timestamp)
            ordinal = self._format_ordinal(group_idx)
            # 计算总时长（秒）
            duration_seconds = (group_end_time - group_start_time).total_seconds()
            duration_str = self._format_duration(duration_seconds)
            # 使用第一条记录的数值和总时长
            history_text += f"{ordinal}: {time_str} {first_value:.2f}/{duration_str}\n"
        
        # 调试信息：显示分组结果
        print(f"[警报记录] 当前共有 {len(self.alert_history)} 条记录，分为 {len(groups)} 组")
        if history_text:
            print(f"[警报记录] 显示内容:\n{history_text}")
        else:
            print(f"[警报记录] 警告：没有显示内容！")
        
        # 更新显示
        self.alert_history_text.setPlainText(history_text)
        # 滚动到底部
        self.alert_history_text.verticalScrollBar().setValue(
            self.alert_history_text.verticalScrollBar().maximum()
        )
    
    def show_alert(self, timestamp, previous_value, current_value, drop_amount):
        """发出警报（只播放声音，不显示弹窗）"""
        try:
            # 确保 current_value 是有效的浮点数
            try:
                current_value = float(current_value)
            except:
                # 如果无效，尝试从 number_label 获取
                try:
                    label_text = self.number_label.text()
                    number_match = re.search(r'(\d+\.\d+)', label_text)
                    if number_match:
                        current_value = float(number_match.group(1))
                    else:
                        current_value = 0.0
                except:
                    current_value = 0.0
            
            # 更新数字显示（精准显示，不补0）
            formatted_number = f"{current_value:.2f}"
            self.update_number_display(formatted_number)
            
            # 记录警报时间（包含数值）
            self._update_alert_history(timestamp, current_value)
            
            # 发送 Telegram 警报响起消息
            if drop_amount == 0.0:  # 停止跳动警报
                # 计算当前序号（根据警报记录组数，在记录后计算）
                groups = self._get_alert_groups()
                ordinal = self._format_ordinal(len(groups))
                time_str = self._format_time_12h(timestamp)
                
                # 记录当前警报信息（用于停止时发送）
                self.current_alert_info = {
                    'ordinal': ordinal,
                    'start_time': timestamp,
                    'start_time_str': time_str,
                    'value': current_value
                }
                
                # 发送 Telegram 消息
                message = f"🚨 Alarm Triggered\n\nSequence: {ordinal}\n\nTime: {time_str}"
                self.send_telegram_message(message)
            
            # 播放警报音，不显示弹窗提示
            if self.alert_sound_enabled and self.detector and self.detector.alert_enabled:
                try:
                    # 如果drop_amount为0，表示停止跳动，播放三声
                    if drop_amount == 0.0:
                        # 播放三声Beep（停止1秒警报）
                        for i in range(3):
                            winsound.Beep(1000, 300)
                            if i < 2:  # 前两声之间加间隔，最后一声不需要
                                time.sleep(0.1)  # 短暂间隔
                    else:
                        # 其他情况播放两声Beep（兼容旧逻辑）
                        winsound.Beep(1000, 300)
                    time.sleep(0.1)  # 短暂间隔
                    winsound.Beep(1000, 300)
                except:
                    pass
            
        except Exception as e:
            print(f"[警报] 发出警报失败: {e}")
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        try:
            print("[操作] 窗口正在关闭...")
            # 保存窗口位置
            self.save_config()
            # 隐藏区域覆盖层
            self.hide_region_overlay()
            # 关闭日志窗口
            if self.log_window:
                self.log_window.close()
            # 恢复标准输出
            if hasattr(self, 'original_stdout'):
                sys.stdout = self.original_stdout
            # 停止检测线程
            if self.detector:
                self.detector.running = False
                if self.detector.isRunning():
                    self.detector.wait(3000)  # 等待最多3秒
            print("[操作] 检测线程已停止")
        except Exception as e:
            print(f"[错误] 关闭窗口时出错: {e}")
        finally:
            event.accept()


class MegaBombApp:
    """MEGA 💣 检测应用程序"""
    
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.window = None
        self.detector = None
        
    def run(self):
        """运行应用程序"""
        try:
            print("正在启动MEGA 💣检测系统...")
            sys.stdout.flush()
            print()
            
            # 创建主窗口
            self.window = MegaBombMainWindow()
            self.window.show()
            
            # 创建检测线程（传入检测区域）
            self.detector = MegaBombDetector(
                check_interval=0.005,  # 检测间隔：5ms，加速检测
                detection_region=self.window.detection_region
            )
            self.detector.alert_triggered.connect(self.window.show_alert)
            self.detector.number_updated.connect(self.window.update_number_display)
            
            # 将检测器保存到窗口，以便窗口可以访问
            self.window.detector = self.detector
            
            # 检查是否已选择区域
            if not self.window.detection_region:
                print("[提示] 未设置检测区域")
                sys.stdout.flush()
                reply = QMessageBox.question(
                    self.window,
                    "选择检测区域",
                    "尚未选择检测区域！\n\n是否现在选择？\n（选择后OCR将只检测该区域内的数字）",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    print("[操作] 用户选择现在设置区域")
                    sys.stdout.flush()
                    self.window.select_region()
                    # 不自动启动检测，等待用户手动点击"开始检测"按钮
                else:
                    print("[操作] 用户选择稍后设置区域")
                    sys.stdout.flush()
                    QMessageBox.information(
                        self.window,
                        "Information",
                        "You can click 'Select Region' button in the window to set detection region.\n\n"
                        "If no region is selected, the entire screen will be detected (may be slower and less accurate).\n\n"
                        "After setting region, please click 'Start' button to begin detection."
                    )
                    # 不自动启动检测，等待用户手动点击"开始检测"按钮
            else:
                print(f"[配置] 已加载检测区域: {self.window.detection_region.width()}x{self.window.detection_region.height()}")
                sys.stdout.flush()
                # 已加载区域，自动启动检测
                print("[操作] 检测到已保存的区域，自动启动检测...")
                # 使用QTimer延迟启动，确保窗口已完全初始化
                QTimer.singleShot(500, lambda: self.window.toggle_detection() if self.window.detector else None)
            
            # 启动Qt事件循环（这是关键！）
            try:
                sys.exit(self.app.exec())
            except KeyboardInterrupt:
                print("\n正在停止检测系统...")
                if self.detector:
                    self.detector.running = False
                    self.detector.wait(2000)
                print("检测系统已停止")
        except Exception as e:
            print(f"[错误] 程序运行异常: {e}")
            import traceback
            traceback.print_exc()
            sys.stdout.flush()
            input("按Enter键退出...")
            sys.exit(1)
    
    def start_detection(self):
        """启动检测"""
        if self.detector and not self.detector.isRunning():
            # 更新检测区域（如果用户选择了新区域）
            if self.window.detection_region:
                self.detector.detection_region = self.window.detection_region
                print(f"[启动] 检测区域: ({self.window.detection_region.x()}, {self.window.detection_region.y()}) {self.window.detection_region.width()}x{self.window.detection_region.height()}")
            else:
                print(f"[启动] 检测区域: 全屏")
            sys.stdout.flush()
            
            self.detector.start()
            print("检测系统运行中...")
            print("可以在窗口中点击'停止警报'按钮来停止警报")
            print()
            sys.stdout.flush()
    
    def start_detection_after_region_selected(self):
        """区域选择完成后启动检测"""
        if self.window.detection_region:
            self.detector.detection_region = self.window.detection_region
            print(f"[启动] 区域选择完成，检测区域: ({self.window.detection_region.x()}, {self.window.detection_region.y()}) {self.window.detection_region.width()}x{self.window.detection_region.height()}")
            sys.stdout.flush()
        
        self.start_detection()
    
    def update_detector_region(self):
        """更新检测器的区域"""
        if self.detector and self.window.detection_region:
            self.detector.detection_region = self.window.detection_region
            print(f"[更新] 检测区域已更新: {self.window.detection_region}")


def main():
    """主函数"""
    try:
        app = MegaBombApp()
        app.run()
    except Exception as e:
        print(f"程序异常: {e}")
        import traceback
        traceback.print_exc()
        input("按Enter键退出...")


if __name__ == "__main__":
    main()

