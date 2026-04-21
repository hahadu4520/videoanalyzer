import os
import json
import base64
from typing import List, Optional
import sys

import requests
from tqdm import tqdm

from .datatypes import Shot, ShotAnalysis
from .utils import Config


ANALYSIS_PROMPT = """这是电视剧拉片分析的一个镜头。请分析这个镜头：

1. **景别**：从以下选择一个：远景/全景/中景/近景/特写/大特写
2. **运镜方式**：从以下选择一个：固定/推/拉/摇/移/跟/升降/甩/其他
3. **构图特点**：简要描述主要构图方式（例如：中心构图、三分法、对称构图、框架构图、引导线、开放式构图等）
4. **内容描述**：简洁描述画面中有什么，人物位置和动作
5. **光影特点**：描述光影特点（例如：自然光、侧光、逆光、顶光、低光、高对比度等）
6. **转场类型**：从以下选择一个：硬切/叠化/淡入淡出/划像/其他
7. **简要评析**：这个镜头在叙事中的作用是什么（1-2句话）

{% if dialogue %}
台词内容：
{{ dialogue }}
{% endif %}

请严格以 JSON 格式输出，字段如下：
{
  "shot_size": "...",
  "camera_movement": "...",
  "composition": "...",
  "content": "...",
  "lighting": "...",
  "transition": "...",
  "note": "..."
}

只输出 JSON，不要有其他文字。
"""


class ClaudeAnalyzer:
    def __init__(self, config: Config, api_key: Optional[str] = None):
        self.config = config
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")
        self.api_url = "https://api.anthropic.com/v1/messages"

    def encode_image(self, image_path: str) -> str:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def analyze_shot(self, shot: Shot, project_dir: str) -> ShotAnalysis:
        """Analyze a single shot."""
        # Build prompt
        from jinja2 import Template
        template = Template(ANALYSIS_PROMPT)
        dialogue_text = "\n".join(d.text for d in shot.dialogue) if shot.dialogue else ""
        prompt = template.render(dialogue=dialogue_text)

        # Get full image path
        if not shot.frame_path:
            raise ValueError(f"No frame for shot {shot.shot_id}")
        image_path = os.path.join(project_dir, shot.frame_path)

        # Build request
        image_b64 = self.encode_image(image_path)
        payload = {
            "model": self.config.claude_model,
            "max_tokens": self.config.max_tokens_per_shot,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": image_b64
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }

        response = requests.post(self.api_url, json=payload, headers=headers)
        if response.status_code != 200:
            raise RuntimeError(f"Claude API error: {response.status_code} {response.text}")

        data = response.json()
        content = data["content"][0]["text"]

        # Extract JSON from response (sometimes wrapped in ```json ... ```)
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:-3].strip()
        elif content.startswith("```"):
            content = content[3:-3].strip()

        result = json.loads(content)

        return ShotAnalysis(**result)

    def analyze_all(
        self,
        shots: List[Shot],
        project_dir: str,
        force_reanalyze: bool = False
    ) -> None:
        """Analyze all shots that don't have analysis yet."""
        to_analyze = [s for s in shots if force_reanalyze or s.analysis is None]

        if not to_analyze:
            print("No shots need analysis")
            return

        print(f"Analyzing {len(to_analyze)} shots...")
        for shot in tqdm(to_analyze, file=sys.stdout):
            try:
                shot.analysis = self.analyze_shot(shot, project_dir)
            except Exception as e:
                print(f"Error analyzing shot {shot.shot_id}: {e}")
                # Leave analysis as None, user can retry later
                continue