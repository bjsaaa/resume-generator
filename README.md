# 🎯 智能简历生成器 (Smart Resume Generator)

基于 **Flask + ReportLab** 的本地网页版简历生成工具：粘贴目标岗位的招聘要求（JD），自动提取技能关键词并对简历内容做匹配排序与加粗高亮，支持多套模板切换、照片上传、实时 PDF 预览与导出。

## ✨ 功能特点

- **JD 关键词智能匹配**：粘贴招聘要求后自动识别技能关键词（语言、框架、数据库、AI/大模型、数据治理、工程化等）
- **动态排序与高亮**：工作经历、项目经历、技能按 JD 相关度重新排序，命中关键词在 PDF 中自动加粗
- **多套模板切换**：
  - 经典蓝 · 单栏（商务通用）
  - 现代双栏 · 侧边栏（照片/联系方式/教育/技能在左，经历/项目在右）
  - 极简黑白 · 紧凑（适合技术岗 / ATS 解析）
- **逐项表单填写**：基本信息、教育背景、工作经历、项目经历、专业技能、其他信息，支持动态增删条目
- **照片与可选字段**：支持上传个人照片；地址、GitHub 等设为选填，并可单独开关是否在简历中显示
- **实时 PDF 预览**：修改内容或切换模板后，右侧实时渲染 PDF，满意后再下载
- **本地隐私安全**：资料默认保存在你自己的 `profile.json` 或浏览器中，支持导出/保存

## 🧱 技术栈

- Python 3
- Flask（Web 服务与接口）
- ReportLab（PDF 排版与渲染）
- Pillow（图片处理）
- 原生 HTML / CSS / JavaScript（单页交互与 PDF iframe 预览）

## 📁 项目结构

```text
resume_web/
├── app.py                  # Flask 后端路由与接口
├── resume_gen.py           # JD 关键词提取、匹配排序与多模板 PDF 渲染
├── profile.json            # 个人资料示例数据
├── requirements.txt        # Python 依赖
├── .gitignore
└── templates/
    └── index.html          # 前端表单、模板切换与实时预览页面
## 快速使用教程

### 

在项目目录打开终端，执行：

```bash
pip install -r requirements.txt
python app.py
