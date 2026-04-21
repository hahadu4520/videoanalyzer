# TV Shot Breakdown 工具使用说明

## 项目介绍

本工具用于自动分析视频文件，进行镜头分割（shot boundary detection）和AI结构化分析，最终生成可视化的分镜报告。支持抽帧、切片、分镜数据导出和交互式网页报告生成。

## 环境要求

1.  **FFmpeg**：需要安装FFmpeg用于视频处理（抽帧、切片等操作）
2.  **Anthropic API密钥**：需要设置`ANTHROPIC_API_KEY`环境变量以使用AI分析功能

## 安装依赖

在项目根目录下执行：

```bash
pip install -r requirements.txt
```

## 使用流程

### 第一步：启动分镜分析

```bash
python main.py start /path/to/video.mp4 --title "剧名"
```

示例：
```bash
python main.py start /Users/duu/Desktop/libtv-case.mov --title "测试剧集"
```

执行后会生成一个项目ID，用于后续的所有操作。

### 第二步：检查预分镜结果

程序会自动打开`preview.html`文件，你可以在此页面中检查自动分镜的结果，标记需要合并或分割的镜头位置。

### 第三步：手动修正分镜

```bash
python main.py correct <project_id> --merge 12:13 --split 45.5
```

- `--merge 12:13`：合并第12和第13个镜头
- `--split 45.5`：在第45.5秒处分割镜头

可以多次执行该命令进行修正，直到分镜结果符合预期。

### 第四步：重复检查修正

重复执行第二步和第三步，直到所有镜头分割都正确无误。

### 第五步：运行AI分析

```bash
python main.py analyze <project_id>
```

该命令会使用AI对每个镜头进行内容分析，并生成结构化的分析数据。

### 第六步：生成最终报告

> 注：该步骤一般不需要手动执行，`analyze`命令执行完成后会自动生成报告

```bash
python main.py generate <project_id>
```

### 第七步：查看最终报告

打开以下路径查看完整的分镜分析报告：

```
output/{project_id}/index.html
```

## 输出文件说明

执行完成后，`output/{project_id}/` 目录下会生成以下文件：

1.  **`frames/`**：视频抽帧结果，每个镜头提取关键帧
2.  **`slices/`**：按镜头切割的独立视频片段
3.  **`data.json`**：结构化的分镜分析数据
4.  **`shots.csv`**：分镜表，包含每个镜头的时间码、时长等信息
5.  **`index.html`**：交互式分镜报告网页

## 示例演示

以测试视频 `/Users/duu/Desktop/libtv-case.mov` 为例：

1.  启动分析：
    ```bash
    python main.py start /Users/duu/Desktop/libtv-case.mov --title "测试剧集"
    ```
2.  检查预览并修正分镜
3.  运行AI分析：
    ```bash
    python main.py analyze test-project-xxxx
    ```
4.  查看报告：
    ```bash
    open output/test-project-xxxx/index.html
    ```