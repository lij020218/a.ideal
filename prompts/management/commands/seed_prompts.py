from django.core.management.base import BaseCommand
from prompts.models import Prompt, Category

class Command(BaseCommand):
    help = "Insert initial marketing prompts"

    def handle(self, *args, **options):
        # 카테고리 확보 (없으면 생성)
        marketing, _ = Category.objects.get_or_create(
            name="마케팅",
            defaults={"description": "마케팅 관련 프롬프트", "order": 1},
        )

        # 프롬프트 목록
        prompts = [
            {
                "title": "블로그 포스트 작성",
                "content": (
                    "너는 전문적인 B2B SaaS 마케터야. 우리 회사 솔루션 'XYZ'를 소개하는 블로그 포스트 초안을 작성해 줘. "
                    "주요 타겟은 중소기업 CEO고, 핵심 메시지는 '복잡한 업무 프로세스를 자동화하여 비용 절감'이야. "
                    "블로그 포스트는 문제-해결-결과의 PAS(Problem-Agitate-Solution) 프레임워크를 적용하고, "
                    "길이는 1,000자 내외로 해줘."
                ),
                "tags": "마케팅,블로그,콘텐츠",
            },
            {
                "title": "SNS 광고 카피",
                "content": (
                    "우리 신제품 '오트밀 쿠키'의 인스타그램 광고 카피 3가지를 작성해 줘. "
                    "타겟은 건강에 관심이 많은 20대 여성들이야. "
                    "톤앤매너는 친근하고 캐주얼하게 부탁해. "
                    "각각의 카피에 어울리는 해시태그 5개도 함께 추천해 줘."
                ),
                "tags": "마케팅,SNS,광고",
            },
            {
                "title": "뉴스레터 제목",
                "content": (
                    "다음 주에 보낼 뉴스레터의 제목 5가지를 추천해 줘. "
                    "내용은 AI 기술을 활용해 업무 효율을 높이는 팁에 대한 거야. "
                    "독자층은 IT 업계 종사자들이고, 클릭을 유도할 수 있는 후킹한 제목으로 만들어 줘."
                ),
                "tags": "마케팅,뉴스레터,콘텐츠",
            },
            {
                "title": "랜딩페이지 헤드라인",
                "content": (
                    "신규 출시한 SaaS 서비스 'AlphaCRM'의 랜딩페이지 헤드라인을 작성해 줘. "
                    "타겟은 스타트업 창업자고, 강조할 메시지는 '고객 관리 자동화로 매출 성장을 돕는다'야. "
                    "3가지 제안안을 만들어줘."
                ),
                "tags": "마케팅,랜딩페이지,광고",
            },
            {
                "title": "이벤트 홍보 이메일",
                "content": (
                    "다음 달 열리는 온라인 웨비나 홍보 이메일을 작성해 줘. "
                    "주제는 'AI를 활용한 마케팅 자동화 전략'이고, 타겟은 마케팅 담당자야. "
                    "이메일 제목 3개와 본문 초안을 작성해 줘."
                ),
                "tags": "마케팅,이메일,프로모션",
            },
        ]

        # DB에 데이터 추가
        for p in prompts:
            Prompt.objects.get_or_create(
                title=p["title"],
                category=marketing,
                defaults={
                    "content": p["content"],
                    "tags": p["tags"],
                    "status": "published",
                },
            )

        self.stdout.write(self.style.SUCCESS("✅ 마케팅 프롬프트 seed 완료!"))
