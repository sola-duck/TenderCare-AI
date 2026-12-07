"""Five-day home early-intervention activity plan generator for TenderCare-AI.

Generates age-banded (0-12, 13-24, 25-36, 37-48, 49-72 months) and
domain-targeted 5-day parent-child interaction plans using pure Python stdlib.
"""

from __future__ import annotations

from typing import Any

CANONICAL_DOMAINS: tuple[str, ...] = (
    "語言溝通",
    "粗大動作",
    "精細動作",
    "認知學習",
    "社會情緒與互動",
)

# Age-band -> Domain -> list of 2 distinct activity templates.
# Each template has: theme, duration_minutes (15-30), activity_title,
# materials, steps (>=3), observation_checkpoints (>=2), teacher_feedback_prompt.
_ACTIVITY_LIBRARY: dict[str, dict[str, list[dict[str, Any]]]] = {
    "0-12": {
        "語言溝通": [
            {
                "theme": "面對面聲音回應與韻律對話",
                "duration_minutes": 15,
                "activity_title": "面對面嘟嘟聲與微笑輪替遊戲",
                "materials": ["柔軟小抱枕", "家長的臉部表情與聲音"],
                "steps": [
                    "將寶寶安穩抱在懷中或躺於軟墊上，與寶寶視線保持約 20 至 30 公分平視。",
                    "當寶寶發出啊、嗚或嘟嘟聲時，立即微笑並用柔和誇張的語調模仿相同的聲音回應。",
                    "停頓 3 至 5 秒給寶寶等待空間，觀察寶寶是否再次發聲或踢腳，形成輪替小對話。",
                    "搭配輕拍胸口或撫摸手臂，加入「爸爸」、「媽媽」等單音節重複呼喚。",
                ],
                "observation_checkpoints": [
                    "寶寶聽到大人回應時是否會轉頭注視或露出微笑",
                    "停頓等待期間是否嘗試再次發出聲音或張嘴模仿口型",
                ],
                "teacher_feedback_prompt": "請老師或托育人員協助觀察寶寶對人聲呼喚轉頭定位及輪替發聲的頻率。",
            },
            {
                "theme": "指物命名與生活聲響探索",
                "duration_minutes": 15,
                "activity_title": "布書翻翻看與手指引導遊戲",
                "materials": ["高對比布書或硬頁圖卡", "發出沙沙聲的小搖鈴"],
                "steps": [
                    "坐在安靜光線充足處，手拿顏色鮮明圖卡在寶寶視線前方緩慢移動吸引注視。",
                    "輕輕搖動搖鈴發出清脆聲響後，用食指指著圖案說出單一疊字詞（如「汪汪」、「球球」）。",
                    "引導寶寶的小手觸摸布書不同材質，同步用簡短詞彙描述觸感與聲音。",
                ],
                "observation_checkpoints": [
                    "寶寶視線是否能追隨移動中的圖卡並停留 3 秒以上",
                    "聽到搖鈴或疊字詞時是否出現眼神尋聲或肢體興奮反應",
                ],
                "teacher_feedback_prompt": "請老師記錄寶寶在照顧者指著物品時，是否開始追視或伸手回應。",
            },
        ],
        "粗大動作": [
            {
                "theme": "俯臥抬頭與抗重力軀幹啟動",
                "duration_minutes": 15,
                "activity_title": "毛巾捲趴趴看風景時間",
                "materials": ["摺疊小浴巾或哺乳枕", "不會破的小鏡子或發亮玩具"],
                "steps": [
                    "將小浴巾捲成圓柱狀墊在寶寶腋下胸口處，協助寶寶安全趴在平坦遊戲墊上。",
                    "在寶寶正前方約 30 公分處放置安全鏡或發聲玩具，吸引寶寶抬頭與用手肘撐起。",
                    "每次練習 2 至 3 分鐘後協助翻身休息，一天分段累積總計約 15 分鐘。",
                ],
                "observation_checkpoints": [
                    "趴姿下頭部抬起角度與維持穩定的秒數是否逐步增加",
                    "雙手前臂是否願意共同支撐在墊面上且左右較為對稱",
                ],
                "teacher_feedback_prompt": "請協助觀察寶寶在趴姿或坐姿支撐時，頭頸穩定度與兩側手腳出力的對稱性。",
            },
            {
                "theme": "翻身誘發與坐姿平衡支持",
                "duration_minutes": 15,
                "activity_title": "側邊玩具引導翻身小體操",
                "materials": ["防滑遊戲地墊", "寶寶喜歡的彩色搖鈴"],
                "steps": [
                    "讓寶寶仰躺於軟墊上，先用微笑與聲音吸引寶寶專注看正上方的搖鈴。",
                    "將搖鈴緩慢移動至寶寶身體左側或右側斜上方，鼓勵視線與骨盆自然帶動翻身。",
                    "若寶寶卡在側躺位置，可輕托其下方大腿或骨盆給一點溫柔助力完成翻身並給予擁抱。",
                ],
                "observation_checkpoints": [
                    "寶寶左右兩側翻身意願與協調度是否相近",
                    "坐姿有大人輕扶骨盆時，軀幹是否能漸漸挺直不向單側傾倒",
                ],
                "teacher_feedback_prompt": "請觀察寶寶在日常換尿布或墊上活動時，翻身與側撐動作是否流暢。",
            },
        ],
        "精細動作": [
            {
                "theme": "胸前中線伸手與雙手對碰",
                "duration_minutes": 15,
                "activity_title": "彩虹絲巾抓抓樂",
                "materials": ["輕薄透氣紗布巾或絲巾", "大握把矽膠固齒器"],
                "steps": [
                    "讓寶寶仰躺或靠坐，家長將色彩鮮明的紗布巾垂掛在寶寶胸口上方伸手可及處。",
                    "輕輕碰觸寶寶手背引導張開手掌，鼓勵雙手往胸前中線伸出並抓住紗布巾。",
                    "當寶寶抓住後，輕柔緩慢拉動絲巾製造微小阻力，促進抓握力量與雙手合攏探索。",
                ],
                "observation_checkpoints": [
                    "寶寶手掌在非睡眠狀態時是否能自然張開伸向玩具",
                    "雙手是否能在胸前中線互相碰觸或嘗試換手拿取物品",
                ],
                "teacher_feedback_prompt": "請協助留意寶寶兩隻手主動伸手抓物與張開握拳的對稱情形。",
            },
            {
                "theme": "指腹抓握與容器放入探索",
                "duration_minutes": 15,
                "activity_title": "大口徑盒子拿取與敲敲樂",
                "materials": ["寬口塑膠碗", "安全大塊積木或軟質小球"],
                "steps": [
                    "在穩固坐姿下，於寶寶面前桌上放置寬口塑膠碗與 2 至 3 顆大軟球。",
                    "示範用手拿起軟球再放進碗裡發出清脆聲音，邀請寶寶模仿拿取與鬆手動作。",
                    "若寶寶只拿住不放，可輕輕用手指從旁觸碰碗緣引導「放進來」的動作。",
                ],
                "observation_checkpoints": [
                    "寶寶是否願意用拇指與其餘手指合力握住玩具",
                    "雙手敲擊或嘗試將物品放入寬口容器時的視線專注度",
                ],
                "teacher_feedback_prompt": "請老師觀察寶寶抓取小點心或玩具時，是否開始嘗試用指腹捏拿。",
            },
        ],
        "認知學習": [
            {
                "theme": "物體恆存與視覺追蹤啟蒙",
                "duration_minutes": 15,
                "activity_title": "躲貓貓紗巾尋寶遊戲",
                "materials": ["小手帕或紗布巾", "寶寶最喜歡的發聲玩偶"],
                "steps": [
                    "在寶寶注視下，將小玩偶放在桌上並用紗布巾蓋住一半讓玩偶露出一角。",
                    "用充滿期待的語氣問「哇！小熊躲去哪裡了？」，鼓勵寶寶伸手掀開紗布巾。",
                    "待寶寶熟悉後，再練習將玩偶完全蓋住，掀開時開心地拍手歡呼強化因果記憶。",
                ],
                "observation_checkpoints": [
                    "玩具被蓋住後寶寶是否仍記得並伸手掀開紗布巾尋找",
                    "找到玩具時是否展現預期與開心的情緒反應",
                ],
                "teacher_feedback_prompt": "請觀察寶寶在玩具遮蔽或掉落地面時，是否會主動低頭尋找或掀開尋找。",
            },
            {
                "theme": "因果關係與感官回饋連結",
                "duration_minutes": 15,
                "activity_title": "寶特瓶沙鈴搖搖看",
                "materials": ["透明小塑膠瓶（鎖緊瓶蓋）", "彩色豆子或亮片水（密封安全）"],
                "steps": [
                    "製作密封安全的感官瓶，在寶寶面前輕輕搖動讓其看見亮片流動與聽見聲音。",
                    "將感官瓶放在寶寶手中，引導他擺動手腕或拍打瓶身觸發聲音與視覺變化。",
                    "每次寶寶搖動時給予即時口語回饋「搖一搖、有聲音！」，建立動作與結果的連結。",
                ],
                "observation_checkpoints": [
                    "寶寶是否察覺自己的動作會讓瓶子發出聲音而重複嘗試",
                    "對不同速度搖晃造成的聲音大小變化是否表現好奇",
                ],
                "teacher_feedback_prompt": "請協助觀察寶寶操作聲光或按壓玩具時，主動探索因果關係的意願。",
            },
        ],
        "社會情緒與互動": [
            {
                "theme": "社會性微笑與共同眼神焦點",
                "duration_minutes": 15,
                "activity_title": "安全鏡裡的笑臉躲貓貓",
                "materials": ["床邊安全鏡或手持壓克力鏡", "親密照顧者的陪伴"],
                "steps": [
                    "抱著寶寶一起坐在安全鏡前，指著鏡中的自己與寶寶說「看！寶寶在這裡」。",
                    "躲到寶寶肩膀旁再探出頭笑著說「躲貓貓！」，在鏡中與寶寶建立眼神交會。",
                    "當寶寶露出笑容或看向鏡中的大人時，立即給予溫暖擁抱與親吻回應。",
                ],
                "observation_checkpoints": [
                    "寶寶在鏡前是否願意對照顧者的逗弄報以社會性微笑",
                    "聽到聲音後眼神是否能停留並追尋照顧者的臉孔",
                ],
                "teacher_feedback_prompt": "請老師協助記錄寶寶日常被抱起或逗弄時，眼神接觸與微笑回應的狀況。",
            },
            {
                "theme": "早期情感安撫與依附互動",
                "duration_minutes": 15,
                "activity_title": "搖籃曲節奏輕拍安撫時光",
                "materials": ["柔和燈光", "小被巾"],
                "steps": [
                    "選擇寶寶精神穩定時，將其抱在胸口感受大人穩定的呼吸與心跳節奏。",
                    "搭配固定簡短的兒歌旋律，用一致的速度輕拍寶寶背部或輕撫手掌。",
                    "歌唱到特定段落時停下來看著寶寶眼睛微笑，等待寶寶伸手碰觸或微笑再繼續。",
                ],
                "observation_checkpoints": [
                    "寶寶在柔和節奏與擁抱中是否容易安靜下來並放鬆身體",
                    "大人暫停歌聲時是否會看大人的臉表達期待",
                ],
                "teacher_feedback_prompt": "請觀察寶寶在環境轉換或哭鬧時，對成人語氣與肢體安撫的接受程度。",
            },
        ],
    },
    "13-24": {
        "語言溝通": [
            {
                "theme": "需求表達與手勢結合單字",
                "duration_minutes": 15,
                "activity_title": "透明點心罐「開」與「要」遊戲",
                "materials": ["透明有蓋保鮮盒", "孩子喜歡的小餅乾或小車車"],
                "steps": [
                    "將孩子喜歡的餅乾或玩具裝進透明但孩子自己打不開的保鮮盒裡，放在孩子視線內。",
                    "當孩子拿著盒子看您或拉您的手時，蹲下來與他平視，緩慢清晰地示範說「開」或「要」。",
                    "鼓勵孩子發出類似音節或用手指比出「要／開」的手勢，只要有嘗試就立刻打開給予獎勵。",
                ],
                "observation_checkpoints": [
                    "孩子有需求時是否從拉大人手轉為看大人眼睛或發出聲音",
                    "是否願意模仿「要」、「開」、「給」等單字或配合手勢",
                ],
                "teacher_feedback_prompt": "請老師在點心或拿玩具時製造小等待，協助觀察孩子主動比手勢或發聲溝通的頻率。",
            },
            {
                "theme": "日常名詞命名與兒歌填空",
                "duration_minutes": 20,
                "activity_title": "生活百寶袋猜猜看與兒歌停頓",
                "materials": ["不透明布袋", "湯匙、杯子、小車、球等 4 樣日常用品"],
                "steps": [
                    "把日常用品放進布袋，邀請孩子伸手摸出來，每次拿出一件都用誇張語氣命名「哇，是杯子！」。",
                    "示範物品的動作聲音（如喝水咕嚕咕嚕、車車嘟嘟），引導孩子一起模仿擬聲詞。",
                    "唱孩子熟悉的短兒歌（如小星星），在句尾最後一個字故意停住微笑看著他等待接唱。",
                ],
                "observation_checkpoints": [
                    "聽到常用物品名稱時是否能正確指認或拿取對應物品",
                    "在兒歌停頓處是否願意接出單音、擬聲詞或動作",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子在團體唱遊或物品操作時，對生活名詞與擬聲詞的模仿情況。",
            },
        ],
        "粗大動作": [
            {
                "theme": "站立平衡與放手起步支持",
                "duration_minutes": 20,
                "activity_title": "沙發間的勇氣小橋探險",
                "materials": ["高度適中的穩固沙發或矮凳", "防滑軟墊", "孩子喜歡的貼紙或玩偶"],
                "steps": [
                    "將矮凳與沙發保持約一大步距離並於地面鋪好軟墊，把玩偶放在對面沙發上。",
                    "鼓勵孩子扶著沙發側移，接著張開雙手保護在旁邀請他跨出 1 至 2 步走向大人。",
                    "成功走過來時給予大大擊掌，逐漸增加跨步距離建立獨立行走的自信心。",
                ],
                "observation_checkpoints": [
                    "孩子站立放手時的下肢穩定度與雙腳踩地是否平穩",
                    "跨步時是否出現過度緊張或重心明顯偏向單側",
                ],
                "teacher_feedback_prompt": "請老師留意孩子在教室扶物站立、蹲下撿玩具再站起時的下肢肌力表現。",
            },
            {
                "theme": "蹲站轉換與推拉重物核心練習",
                "duration_minutes": 20,
                "activity_title": "小小推車搬運工任務",
                "materials": ["裝有幾本繪本的紙箱或穩固小推箱", "軟球 3 顆"],
                "steps": [
                    "在紙箱內放入適度重量的繪本提供穩定阻力，請孩子雙手推著紙箱從客廳走到房間。",
                    "在路徑中間放兩顆軟球，引導孩子停下來彎腰或蹲下撿球放進箱子裡。",
                    "過程中提醒孩子腳跟踩穩，完成搬運後一起把球倒出來滾動慶祝。",
                ],
                "observation_checkpoints": [
                    "推箱行走時步態是否平穩且雙腳掌完整著地",
                    "蹲下撿球再站起來的過程是否能不扶外物維持平衡",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子戶外活動或走斜坡時，下肢平衡與腳跟落地的狀況。",
            },
        ],
        "精細動作": [
            {
                "theme": "指尖對捏與手腕旋轉控制",
                "duration_minutes": 15,
                "activity_title": "小餅乾夾夾樂與寶特瓶投幣",
                "materials": ["洗淨透明塑膠盒（蓋子開一字細縫）", "彩色大鈕扣或厚紙卡", "米餅小塊"],
                "steps": [
                    "先請孩子用大拇指與食指指尖從淺盤裡捏起小塊米餅放進自己的小碗裡。",
                    "接著拿出開口塑膠盒與大硬紙卡，示範將紙卡轉向對準細縫投入盒中聽聲音。",
                    "鼓勵孩子左右手輪流嘗試，完成 5 張後打開蓋子再倒出來重玩。",
                ],
                "observation_checkpoints": [
                    "拿取細小食物時是否能用拇指與食指對捏而非整把抓握",
                    "投卡片時是否會稍微轉動手腕去對準盒蓋細縫方向",
                ],
                "teacher_feedback_prompt": "請老師在美勞或點心時間觀察孩子指尖捏取與對準洞口投放的精細表現。",
            },
            {
                "theme": "疊高積木與翻書手眼協調",
                "duration_minutes": 15,
                "activity_title": "三層積木小高塔與硬頁書翻翻看",
                "materials": ["大塊正方形木頭或塑膠積木 4 塊", "厚紙板硬頁繪本"],
                "steps": [
                    "與孩子並肩坐在地上，示範輕輕把第二塊積木疊到第一塊上方後慢慢放手。",
                    "邀請孩子嘗試疊高 2 到 3 塊，若疊歪倒下就笑著說「碰！倒下來了」，減少挫折感。",
                    "接著共讀硬頁書，大人先掀開一角預留縫隙，讓孩子用手指自己翻過一頁。",
                ],
                "observation_checkpoints": [
                    "孩子放開積木瞬間的手部控制是否逐漸穩定",
                    "翻硬頁書時是否願意用手指撥開書頁而非整本拍打",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子在操作積木或翻閱繪本時的專注度與受挫反應。",
            },
        ],
        "認知學習": [
            {
                "theme": "功能性遊戲與物品配對認知",
                "duration_minutes": 15,
                "activity_title": "玩偶吃飯與配對回家遊戲",
                "materials": ["絨毛娃娃", "玩具湯匙與塑膠杯", "襪子或鞋子兩雙"],
                "steps": [
                    "拿著絨毛娃娃說「熊熊肚子餓了」，示範拿湯匙假裝舀食物餵熊熊吃飯、拿杯子喝水。",
                    "把湯匙遞給孩子說「換你餵熊熊吃一口」，引導做出符合生活功能的扮演動作。",
                    "接著拿出兩雙不同花色襪子混在一起，請孩子幫忙找出一樣的配對放好。",
                ],
                "observation_checkpoints": [
                    "孩子是否理解玩具的日常功能而非只拿起來敲打或丟擲",
                    "能否從兩組日常物品中找出外觀相同的一對",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子在娃娃角或益智區是否出現簡單假扮遊戲與配對概念。",
            },
            {
                "theme": "簡單單步驟生活指令理解",
                "duration_minutes": 15,
                "activity_title": "小小幫手送東西快遞",
                "materials": ["毛巾、球、繪本各一", "玩具籃"],
                "steps": [
                    "在地板上將三樣孩子認識的物品排開，保持輕鬆愉快的遊戲氣氛。",
                    "一開始搭配手勢說「把球給媽媽」，等孩子拿對後立刻給予熱情擁抱與讚美。",
                    "熟練後嘗試不比手勢只用口語說出單一指令（如「把毛巾放進籃子裡」），觀察理解度。",
                ],
                "observation_checkpoints": [
                    "在沒有手勢提示下，孩子是否能聽懂單一步驟的日常指令",
                    "聽到指令時視線是否能搜尋並鎖定目標物品",
                ],
                "teacher_feedback_prompt": "請協助記錄孩子在課堂上聽從單步驟日常指令的反應速度與理解度。",
            },
        ],
        "社會情緒與互動": [
            {
                "theme": "共同注意力與手指指示分享",
                "duration_minutes": 15,
                "activity_title": "泡泡飛高高眼神追隨遊戲",
                "materials": ["安全吹泡泡水", "亮色氣球一顆"],
                "steps": [
                    "吹出幾個泡泡後蓋上蓋子停下來，等待孩子主動看向您或把泡泡罐遞給您。",
                    "手指著飄在空中的大泡泡驚呼「哇！看上面！大泡泡！」，引導孩子順著您指的方向看並回頭看您。",
                    "每一次眼神交會與分享驚喜後，再吹出下一輪泡泡延續雙向樂趣。",
                ],
                "observation_checkpoints": [
                    "泡泡停下時孩子是否會看大人的眼睛尋求繼續玩",
                    "大人用手指遠處泡泡時，孩子是否願意順著手指方向看去",
                ],
                "teacher_feedback_prompt": "請老師協助觀察孩子看到有趣事物時，是否會指給大人看或回頭確認大人反應。",
            },
            {
                "theme": "轉換玩具彈性與社交輪流起點",
                "duration_minutes": 20,
                "activity_title": "滾球你我他與微笑再見儀式",
                "materials": ["軟質大球", "小鈴鐺"],
                "steps": [
                    "與孩子面對面坐在地板上雙腳張開形成軌道，笑著說「預備～滾給寶寶！」。",
                    "等孩子接住球後，張開雙手微笑等待並引導「換你滾給媽媽／爸爸」，建立一來一往的輪流節奏。",
                    "結束前敲響小鈴鐺唱再見歌，溫和預告「再玩最後一次就要收起來囉」，練習平順結束活動。",
                ],
                "observation_checkpoints": [
                    "滾球來回過程中孩子是否能配合輪流等待與看向對方",
                    "經由預告儀式結束遊戲時，情緒轉換是否較為平穩",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子在與他人一對一互動及活動轉換收玩具時的情緒表現。",
            },
        ],
    },
    "25-36": {
        "語言溝通": [
            {
                "theme": "雙詞組合與需求短句擴展",
                "duration_minutes": 20,
                "activity_title": "鏡子裡的點心商店角色扮演",
                "materials": ["家中鏡子或小餐桌", "2 種切半水果或積木食物", "小盤子"],
                "steps": [
                    "拿出兩種點心擺在眼前，故意只給孩子看而不直接遞上，鼓勵孩子做出選擇。",
                    "當孩子只說單字（如「蘋果」）時，微笑點頭並幫他擴展成兩個詞「要蘋果／吃蘋果」，邀請孩子跟著說一次。",
                    "接著交換角色讓孩子當老闆，大人假裝顧客說「我要喝水」，示範完整雙詞至三詞短句。",
                ],
                "observation_checkpoints": [
                    "孩子是否願意模仿「動詞＋名詞」（如吃蘋果、開車車）的雙詞組合",
                    "在對話等待時眼神與口語互動主動性是否提升",
                ],
                "teacher_feedback_prompt": "請老師協助觀察孩子在點心或自由遊戲時，自發使用兩個字以上短句的頻率。",
            },
            {
                "theme": "語意理解與繪本問答互動",
                "duration_minutes": 20,
                "activity_title": "對話式共讀：誰在做什麼？",
                "materials": ["生活情境繪本（如小寶寶生活或動物圖鑑）", "布偶一隻"],
                "steps": [
                    "共讀時不急著念完文字，先指著插圖問開放式小問題「小狗在做什麼？」或「帽子在哪裡？」。",
                    "若孩子回答不出或仿說問題最後幾個字，可用選擇題提示「小狗在睡覺還是在跑步？」。",
                    "拿布偶假裝跟書中角色打招呼，引導孩子用簡單語句向布偶說明圖畫內容。",
                ],
                "observation_checkpoints": [
                    "孩子是否能指認圖中動作並回答「誰」或「在哪裡」的問題",
                    "聽完選擇提示後是否較少出現直接重複最後兩個字的狀況",
                ],
                "teacher_feedback_prompt": "請協助留意孩子回答簡單問句時，是直接理解回應還是偏向重複大人尾音。",
            },
        ],
        "粗大動作": [
            {
                "theme": "雙腳離地跳躍與動態平衡",
                "duration_minutes": 20,
                "activity_title": "地板膠帶小青蛙跳荷葉",
                "materials": ["紙膠帶或彩色色紙 4 張", "防滑軟墊"],
                "steps": [
                    "在地板貼上 4 張大色紙當作荷葉（間距約 20 公分），與孩子一起蹲低預備。",
                    "大人握住孩子雙手示範雙腳同時用力往上跳說「一、二、跳！」，先練習原地雙腳離地。",
                    "熟練後嘗試只牽單手或放手從第一張荷葉往前跳到下一張，過程中提醒腳跟自然落地。",
                ],
                "observation_checkpoints": [
                    "跳躍時雙腳是否能同時離地與同時落地",
                    "落地瞬間膝蓋彎曲緩衝與維持站立平衡的穩定度",
                ],
                "teacher_feedback_prompt": "請老師在體能時間觀察孩子雙腳跳躍、跑步變向及上下階梯的協調性。",
            },
            {
                "theme": "腳跟落地步態調整與下肢肌力",
                "duration_minutes": 20,
                "activity_title": "動物模仿走：大象踩踩與企鵝腳跟走",
                "materials": ["動物圖卡或手機音樂", "軟抱枕數個"],
                "steps": [
                    "播放輕快音樂，先模仿「大象重重踩」全腳掌用力踏地發出聲音，增加足底本體覺。",
                    "接著在地上鋪一條軟枕路，請孩子赤腳慢慢走過感受不同材質與腳跟踩實的感覺。",
                    "最後模仿「小熊蹲走」拿取遠處積木，自然伸展小腿後側肌群並提升下肢控制力。",
                ],
                "observation_checkpoints": [
                    "赤腳踩過不同觸感墊子時足跟是否願意穩穩接觸地面",
                    "跑步或快走時跌倒絆倒的頻率是否有所觀察記錄",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子穿著鞋子在教室與操場行走時，足跟落地的比例。",
            },
        ],
        "精細動作": [
            {
                "theme": "前臂旋轉與生活自理工具操作",
                "duration_minutes": 20,
                "activity_title": "寶藏瓶蓋扭一扭與湯匙搬豆豆",
                "materials": ["2 個寬口螺旋蓋塑膠罐", "兒童圓頭湯匙", "大顆彩色積木或軟球", "小碗兩個"],
                "steps": [
                    "將孩子喜歡的小貼紙放進透明塑膠罐，蓋子稍微轉鬆不鎖死，邀請孩子雙手捧住旋轉打開。",
                    "接著把大顆玩具放入左邊碗中，請孩子練習右手拿湯匙舀起來放到右邊碗裡不灑出。",
                    "若孩子會用大拇指朝上的握法，給予口頭肯定「手腕轉得很好喔！」。",
                ],
                "observation_checkpoints": [
                    "旋轉瓶蓋時兩隻手是否能一隻穩穩扶住瓶身、另一隻旋轉",
                    "拿湯匙舀物時手腕穩定度與減少掉落的進步情形",
                ],
                "teacher_feedback_prompt": "請老師協助觀察孩子午點或午餐自行使用湯匙進食時的握法與穩定度。",
            },
            {
                "theme": "控筆畫線與雙手配合建構",
                "duration_minutes": 20,
                "activity_title": "粗蠟筆開汽車畫馬路",
                "materials": ["粗短三角形蠟筆", "大張圖畫紙", "小汽車 1 台"],
                "steps": [
                    "選擇較粗短的蠟筆方便三指抓握，在白紙兩端畫上小房子與停車場貼紙。",
                    "請孩子拿蠟筆從房子畫一條線連到停車場幫小車車鋪馬路，先練習直線與大圓圈。",
                    "畫好後開著小汽車沿著畫出來的線條前進，增添視覺追蹤與手部控制的成就感。",
                ],
                "observation_checkpoints": [
                    "握蠟筆時是否開始嘗試用指腹控制而非整把緊握僵硬",
                    "仿畫直線或圓圈時另一隻手是否會主動壓住紙張",
                ],
                "teacher_feedback_prompt": "請協助留意孩子在教室塗鴉或黏貼美勞時的手指力量與手眼配合。",
            },
        ],
        "認知學習": [
            {
                "theme": "顏色形狀配對與早期分類",
                "duration_minutes": 20,
                "activity_title": "彩色襪子與積木分類小管家",
                "materials": ["紅黃藍三色積木或色紙盤", "混色日常小物品 6 件"],
                "steps": [
                    "在桌上擺出紅、黃、藍三個色紙盤當作「顏色的家」，先從兩個對比鮮明顏色開始。",
                    "一次拿出一塊積木問「這是紅色，它的家在哪裡？」，引導孩子放進對應色盤。",
                    "熟練後加入第三種顏色，並把積木換成生活用品（紅蘋果、黃香蕉玩具）練習跨物件概念。",
                ],
                "observation_checkpoints": [
                    "孩子是否能正確配對紅、黃、藍等基本顏色並歸位",
                    "當面對 3 種顏色混雜時專注持續整理的時間",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子在整理玩具或益智操作時，對顏色及形狀分類的理解程度。",
            },
            {
                "theme": "象徵性假想遊戲擴展",
                "duration_minutes": 20,
                "activity_title": "小動物看醫生與洗澡扮演",
                "materials": ["兩隻動物玩偶", "乾淨小布條", "小塑膠盒當浴盆", "棉球"],
                "steps": [
                    "設定簡單情節「小熊跌倒了怎麼辦？」，示範用小布條幫小熊輕輕擦拭再貼上紙膠帶。",
                    "邀請孩子幫忙拿棉球幫玩偶量體溫或把玩偶放進盒子假裝洗泡泡澡。",
                    "在遊戲中加入輪流步驟「先洗頭，再洗腳，最後擦乾」，自然延長故事情節與專注力。",
                ],
                "observation_checkpoints": [
                    "孩子是否願意接續大人設定的假想情節並延伸 2 個以上步驟",
                    "遊戲中是否展現對玩偶的照顧與同理表情",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子在扮演區是否出現多元連續的假想互動而非單一重複動作。",
            },
        ],
        "社會情緒與互動": [
            {
                "theme": "打破固執玩法與共同關注分享",
                "duration_minutes": 20,
                "activity_title": "小汽車過山洞輪流互動遊戲",
                "materials": ["兩台玩具小汽車", "硬紙板或繪本搭成的小山洞", "紙杯兩個"],
                "steps": [
                    "若孩子習慣一直轉車輪或排成一排，先溫和加入他的玩法，拿另一台車跟在旁邊輕輕碰一下說「嗶嗶！讓路！」。",
                    "邀請孩子把車推進紙板搭的小山洞裡，大人在山洞另一頭張大眼睛驚喜接車「哇！車車出來了！」。",
                    "在過山洞前偶爾停下等待孩子抬頭看您一眼再放行，自然練習眼神接觸與趣味變化。",
                ],
                "observation_checkpoints": [
                    "大人加入新的小汽車玩法時，孩子是否願意看大人或嘗試過山洞變化",
                    "喚名或互動驚喜時刻，孩子回應眼神接觸與笑容的次數",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子對固定玩法做出微調引導時的彈性反應，以及對點名呼喚的眼神回應。",
            },
            {
                "theme": "情緒辨識與挫折安撫替代方案",
                "duration_minutes": 20,
                "activity_title": "心情臉譜溫度計與抱抱深呼吸",
                "materials": ["畫有開心、生氣、難過表情的簡易紙卡", "軟抱枕"],
                "steps": [
                    "在孩子心情平靜時，一起看表情紙卡並用誇張動作模仿「生氣鼓嘴巴」、「開心笑眯眯」。",
                    "練習當遇到打不開或卡住時，不直接哭鬧而是把抱枕抱緊做「吹蠟燭深呼吸」，同時說「幫忙」。",
                    "家長示範不小心掉東西時自己先念「哇，沒關係，媽媽吸一口氣再來」，做正向情緒示範。",
                ],
                "observation_checkpoints": [
                    "孩子是否能指認出開心與生氣的臉部表情",
                    "小挫折發生時在大人提示下能否較快回穩並接受替代方法",
                ],
                "teacher_feedback_prompt": "請協助留意孩子在教室遇到同儕爭執或操作失敗時，使用口語求助或情緒回穩的速度。",
            },
        ],
    },
    "37-48": {
        "語言溝通": [
            {
                "theme": "完整短句與日常經驗重述",
                "duration_minutes": 20,
                "activity_title": "晚餐桌上的三張照片故事盒",
                "materials": ["手機裡今天拍的 3 張生活照片", "小骰子或抽籤卡"],
                "steps": [
                    "挑選白天散步、吃點心或玩耍的 3 張照片，請孩子選一張最喜歡的分享。",
                    "用「誰、在哪裡、做什麼」的架構引導孩子組成完整句子（如「我和阿嬤去公園溜滑梯」）。",
                    "若語音略顯含糊，大人用自然正確的發音溫柔重說一遍示範，不刻意指責咬字。",
                ],
                "observation_checkpoints": [
                    "孩子是否能用 4 個字以上的完整句型描述照片發生的事件",
                    "講述過程中的語音清晰度與句子因果順序是否逐步提升",
                ],
                "teacher_feedback_prompt": "請老師在分享時間觀察孩子敘述生活經驗的完整度與陌生聽者的理解度。",
            },
            {
                "theme": "對話輪替與語氣節奏流暢練習",
                "duration_minutes": 20,
                "activity_title": "傳聲筒慢慢說對話接龍",
                "materials": ["紙杯兩個與棉線（或捲起的紙筒當麥克風）", "動物圖卡 4 張"],
                "steps": [
                    "拿紙筒當作小麥克風，約定規則「拿到麥克風的人才能說話，另一個人當小耳朵專心聽」。",
                    "大人刻意放慢說話速度、語氣平穩放鬆，與孩子輪流抽動物卡造一個簡短句子。",
                    "過程中若孩子急著說而卡住，溫和提醒「沒關係，我們慢慢來，媽媽等你說完」。",
                ],
                "observation_checkpoints": [
                    "孩子拿到麥克風時是否能耐心等待別人說完再輪流發言",
                    "在放慢節奏與零壓力氛圍下，說話流暢度與自信心表現",
                ],
                "teacher_feedback_prompt": "請老師協助觀察孩子在小組討論時，輪流對話與維持話題連貫性的表現。",
            },
        ],
        "粗大動作": [
            {
                "theme": "單腳站平衡與全身協調控制",
                "duration_minutes": 25,
                "activity_title": "紅鶴金雞獨立與室內障礙冒險島",
                "materials": ["靠墊 3 個", "紙膠帶貼出的獨木橋線", "計時沙漏或數數 1 到 5"],
                "steps": [
                    "在客廳地板貼一條 2 公尺長的直線當作小橋，請孩子雙手張開像小飛機一樣踩線走過去。",
                    "接著模仿「紅鶴站立」，先扶著牆壁或椅子抬起一隻腳數到 3，熟練後試著放手數到 5。",
                    "最後加上跨越抱枕小山丘與鑽過椅子隧道，整合上下肢與動態平衡協調。",
                ],
                "observation_checkpoints": [
                    "沿直線腳跟接腳尖或穩定走完時，身體晃動與踩偏的次數",
                    "單腳站立能否穩定維持 3 至 5 秒且左右腳差距不大",
                ],
                "teacher_feedback_prompt": "請老師在體能課或排隊移動時觀察孩子單腳平衡及閃避障礙物的身體協調力。",
            },
            {
                "theme": "視動球類拋接與動作計畫",
                "duration_minutes": 25,
                "activity_title": "氣球不落地與大球接接樂",
                "materials": ["充氣氣球 1 顆", "輕質大軟球 1 顆", "洗衣籃"],
                "steps": [
                    "先從速度較慢的氣球開始，與孩子輪流向上輕拍氣球保持不落地，練習眼睛追蹤目標。",
                    "換成大軟球站距離約 1.5 公尺，提醒孩子先「張開雙手籃子」準備好再接大人輕拋的球。",
                    "最後挑戰將球投進前方的洗衣籃裡，依成功率微調距離建立動作自信。",
                ],
                "observation_checkpoints": [
                    "球飛過來時孩子雙手是否能及時合攏抱住球",
                    "身體對球的方向與力度調節是否逐步協調",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子參與團體球類或接傳遊戲時的眼神追球與手腳配合情況。",
            },
        ],
        "精細動作": [
            {
                "theme": "雙側手部協調與安全剪刀控制",
                "duration_minutes": 20,
                "activity_title": "義大利麵剪斷任務與串珠項鍊",
                "materials": ["兒童安全圓頭剪刀", "色紙條或揉長條黏土", "大孔木珠與硬頭鞋帶"],
                "steps": [
                    "先用黏土搓成細長「麵條」或準備寬 2 公分的色紙條，練習一手扶穩、另一手用安全剪刀一刀剪斷。",
                    "提醒「大拇指朝上像比讚」的握剪刀姿勢，剪下來的紙片放進小碗當成炒菜材料。",
                    "接著拿硬頭鞋帶串進大孔木珠，練習雙手一穿一拉的雙側分工協調。",
                ],
                "observation_checkpoints": [
                    "握剪刀時拇指朝上維持穩定度與雙手分工扶紙的能力",
                    "串珠時非慣用手是否能確實固定珠子協助線頭穿過",
                ],
                "teacher_feedback_prompt": "請老師在美勞課觀察孩子使用安全剪刀剪紙、塗膠或扣扣子的雙手配合度。",
            },
            {
                "theme": "三指握筆準備與幾何圖形仿畫",
                "duration_minutes": 20,
                "activity_title": "迷宮小車車描線與畫出大太陽",
                "materials": ["短蠟筆或洞洞筆", "白紙", "貼紙數枚"],
                "steps": [
                    "在紙上用點線畫出寬約 2 公分的彎曲賽道，請孩子用蠟筆沿著賽道中心畫過去不要碰到邊線。",
                    "接著示範畫一個大圓圈當太陽，再從圓圈邊緣向外畫直線光芒，練習起點與終點控制。",
                    "在太陽周圍貼上小貼紙裝飾，強化拇指與食指剝貼紙的指尖肌耐力。",
                ],
                "observation_checkpoints": [
                    "握筆是否呈現較穩定的三指抓握而非過度緊繃壓斷筆芯",
                    "畫圓圈與十字交叉線時視覺引導手部停筆的精準度",
                ],
                "teacher_feedback_prompt": "請協助留意孩子在學習區塗色、連連看或剝貼紙時的手部持久力。",
            },
        ],
        "認知學習": [
            {
                "theme": "工作記憶與雙步驟序列執行",
                "duration_minutes": 20,
                "activity_title": "超級小偵探兩件任務挑戰",
                "materials": ["日常物品（遙控器、梳子、小毛巾、襪子）", "計時小遊戲"],
                "steps": [
                    "告訴孩子我們要玩偵探破關遊戲，必須先把任務唸一遍記在腦袋裡再出發。",
                    "給予清楚的兩個連續指令，例如「請先去拿小毛巾，再把梳子放進籃子裡」。",
                    "若孩子只記得一件，溫柔提示「你已經完成第一件了，第二件是什麼呢？」幫助回想。",
                ],
                "observation_checkpoints": [
                    "孩子是否能覆誦並記住 2 至 3 個連續步驟而不中途分心忘記",
                    "完成任務時依照指令順序執行的正確率",
                ],
                "teacher_feedback_prompt": "請老師協助觀察孩子在教室聽到兩步驟生活常規指令時的記憶與執行表現。",
            },
            {
                "theme": "一對一對應點數與空間拼圖",
                "duration_minutes": 20,
                "activity_title": "恐龍吃點心點數與 6 片拼圖",
                "materials": ["小積木或小餅乾 5 個", "數字卡片 1-5", "4 至 6 片大塊拼圖"],
                "steps": [
                    "請孩子手指著每一顆餅乾邊點邊數「1、2、3」，確認手點到哪一顆嘴巴就數到哪個數字。",
                    "大人隨機說「小恐龍想吃 3 顆點心」，請孩子數出剛好 3 顆放進盤子裡。",
                    "接著一起完成 6 片拼圖，引導先找有明顯顏色交界的邊角再轉動方向拼合。",
                ],
                "observation_checkpoints": [
                    "點數物品時手口是否一致（非單純背誦 1 到 10）且能回答「共有幾個」",
                    "拼拼圖時是否懂得旋轉方向觀察圖案細節",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子在數學區進行一對一點數與拼圖空間操作的能力。",
            },
        ],
        "社會情緒與互動": [
            {
                "theme": "同儕合作規則與輪流等待",
                "duration_minutes": 25,
                "activity_title": "桌遊烏龜烏龜慢慢爬與輪流蓋城堡",
                "materials": ["簡易大骰子或顏色轉盤", "積木盒", "沙漏"],
                "steps": [
                    "邀請家人一起圍坐，每人每次輪流只能拿一塊積木往上蓋高高，明確說出「現在輪到誰」。",
                    "練習輪到別人時雙手放在大腿上當「小等待員」，觀察別人把積木放上去的樣子。",
                    "故意在輪流過程中偶爾改變積木顏色順序，練習接受他人想法並合作完成共同城堡。",
                ],
                "observation_checkpoints": [
                    "等待輪流期間是否能抑制衝動不直接伸手搶奪積木",
                    "是否開始關注同桌夥伴的動作並一起為完成城堡歡呼",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子在小組桌遊或積木角與同儕分享、等待輪流的表現。",
            },
            {
                "theme": "感官調節與規則彈性適應",
                "duration_minutes": 20,
                "activity_title": "感官觸覺尋寶袋與小小計畫變更日",
                "materials": ["布袋", "海綿、木積木、毛球、冷熱水袋等不同材質物品", "小圖卡行程表"],
                "steps": [
                    "將不同觸感物品放進布袋，讓孩子閉上眼或伸手進去摸猜出是什麼，逐步練習溫和接受多種觸覺經驗。",
                    "拿出小圖卡排出今天玩耍順序（例如：1.畫畫 → 2.積木 → 3.點心），預告視覺化流程增加安全感。",
                    "刻意在安全預告下調整一次順序（貼上驚喜小貼紙），陪孩子練習「計劃改變一下也很好玩喔！」。",
                ],
                "observation_checkpoints": [
                    "面對不熟悉的材質或聲音刺激時，使用自我調節策略的表現",
                    "事前有視覺圖卡預告順序變更時，孩子的適應與情緒穩定度",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子在環境突發小變動或遇到較吵雜團體情境時的自我調節能力。",
            },
        ],
    },
    "49-72": {
        "語言溝通": [
            {
                "theme": "時間因果敘事與社交語用",
                "duration_minutes": 25,
                "activity_title": "四格小故事排排看與小記者採訪",
                "materials": ["4 張自製生活或繪本順序圖卡（如洗手前、抹泡泡、沖水、擦乾）", "玩具麥克風"],
                "steps": [
                    "把 4 張順序打亂的故事圖卡攤開在桌上，請孩子排列出「先發生什麼、後來怎麼樣、最後呢」。",
                    "鼓勵孩子使用「因為……所以……」、「先……然後……」把故事完整講給家人聽。",
                    "接著換孩子當小記者採訪爸爸媽媽「你今天最喜歡什麼食物？為什麼？」，練習聽完別人的回答再追問一句。",
                ],
                "observation_checkpoints": [
                    "孩子是否能依照時間與因果邏輯正確排序並流暢敘述故事",
                    "採訪對話時是否能針對對方的回答接續話題而非自說自話",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子在課堂發表及下課與同儕聊天時，維持話題與因果表達的能力。",
            },
            {
                "theme": "音韻覺識與構音精準表達",
                "duration_minutes": 20,
                "activity_title": "繞口令慢慢唸與猜謎語大賽",
                "materials": ["生活謎語卡片 5 張", "小鏡子"],
                "steps": [
                    "一起照鏡子誇張地做「啊、一、屋、搭、拉」口腔熱身操，觀察舌頭與嘴唇位置變化。",
                    "挑出日常容易唸糊的詞語編成簡短趣味句子，放慢語速清楚朗讀一次再加快一點點挑戰。",
                    "輪流出謎語（例如「長長的、黃黃的、剝皮可以吃的水果是什麼？」），練習用特徵描述代替只說「那個」。",
                ],
                "observation_checkpoints": [
                    "口腔構音動作控制與長句清晰度是否較平時穩固",
                    "出謎語時是否能主動條列 2 個以上線索描述物品特徵",
                ],
                "teacher_feedback_prompt": "請協助留意孩子在陌生情境講述較長句子時，構音清晰度與組織詞彙的速度。",
            },
        ],
        "粗大動作": [
            {
                "theme": "複合體能協調與節奏跳躍",
                "duration_minutes": 25,
                "activity_title": "開合跳節奏挑戰與拋接反彈球",
                "materials": ["彈力球或小籃球", "粉筆或地板膠帶格子"],
                "steps": [
                    "先練習原地分腳跳再合腳跳，搭配拍手節奏「開、合、開、合」做 5 組。",
                    "進行地板彈跳球互動：將球往地上拍彈起後接住，熟練後互相彈地傳球給對方。",
                    "在地板貼出 4 格跳格子路線，結合單腳跳與雙腳跳完成路線挑戰。",
                ],
                "observation_checkpoints": [
                    "上下肢同時協調（開合跳手腳配合）的時序同步性",
                    "接反彈球時預判球彈跳高度與時機的準確率",
                ],
                "teacher_feedback_prompt": "請老師在體育或律動時間觀察孩子跟隨示範學習新複合動作的速度與協調性。",
            },
            {
                "theme": "核心肌耐力與空間閃避敏捷力",
                "duration_minutes": 25,
                "activity_title": "螃蟹橫走傳球賽",
                "materials": ["軟墊", "小玩偶 3 隻", "小籃子"],
                "steps": [
                    "雙手雙腳撐地屁股離地模仿「小螃蟹」橫向移動，將小玩偶放在肚子上從起點運到籃子旁。",
                    "中途放兩個軟抱枕當礁石，練習左右移動閃避障礙不碰倒。",
                    "休息時練習「超人飛飛」俯臥抬胸維持 5 秒，強化背部核心肌群支撐學前坐姿耐力。",
                ],
                "observation_checkpoints": [
                    "支撐身體移動時核心穩定度與手腕肩帶耐力",
                    "左右橫向移動閃避障礙物的空間感知與反應速度",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子長時間坐在桌前畫圖或聽課時，軀幹姿勢維持與不易疲勞程度。",
            },
        ],
        "精細動作": [
            {
                "theme": "學前運筆控筆與虎口肌耐力",
                "duration_minutes": 20,
                "activity_title": "筷子夾毛球與迷宮格子尋寶",
                "materials": ["兒童學習筷或曬衣夾", "彩色毛球或海綿方塊", "印有大方格與曲折路徑的畫紙", "鉛筆"],
                "steps": [
                    "先用曬衣夾或學習筷練習把海綿方塊從碗裡夾進蛋盒格子，訓練虎口開合與前三指施力。",
                    "拿出鉛筆提醒輕握不緊繃，挑戰在 2 公分方格內描畫簡單數字或圖形不壓線。",
                    "每完成一小段迷宮即休息甩甩手 10 秒，培養輕鬆持久的書寫前肌耐力。",
                ],
                "observation_checkpoints": [
                    "使用夾子或學習筷時虎口是否呈圓形支撐而不塌陷",
                    "運筆控線時手腕痠痛頻率與線條穩定度",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子操作剪刀、使用餐具及進行描線塗色時的手指分化與耐力。",
            },
            {
                "theme": "精緻雙手工具操作與生活自理獨立",
                "duration_minutes": 20,
                "activity_title": "鈕扣小衣架與摺紙青蛙比賽",
                "materials": ["有大鈕扣的外套", "正方形色紙兩張"],
                "steps": [
                    "把外套平放在桌上，請孩子雙手配合把鈕扣對準扣眼扣好再解開，練習由下而上對齊。",
                    "接著跟著大人步驟一起摺簡易紙飛機或紙青蛙，學習用手指把紙角對齊邊線壓平摺痕。",
                    "摺好後用手指按壓青蛙尾部讓它往前跳，增添精細控制成就感。",
                ],
                "observation_checkpoints": [
                    "扣鈕扣與對齊紙張邊角時兩側手部協調分工的熟練度",
                    "指腹壓平摺痕的力量控制與步驟跟隨能力",
                ],
                "teacher_feedback_prompt": "請協助留意孩子在學校穿脫外套、整理書包及美勞摺紙的自理獨立度。",
            },
        ],
        "認知學習": [
            {
                "theme": "學前邏輯推理與問題解決彈性",
                "duration_minutes": 25,
                "activity_title": "為什麼偵探社與桌遊策略小幫手",
                "materials": ["日常物品（雨傘、手電筒、冰塊）", "簡易配對卡或棋盤遊戲"],
                "steps": [
                    "提出生活小問題討論「為什麼下雨出門要帶傘？」、「冰塊放在太陽下會變成什麼？」，引導說出因果推論。",
                    "玩簡易棋盤遊戲時遇到阻礙，討論「如果這條路被擋住，我們還可以想哪兩種辦法？」，練習認知彈性。",
                    "輸贏結果出現時練習說「雖然這次沒贏，但我下次可以試試看別的方法」，培養抗挫思維。",
                ],
                "observation_checkpoints": [
                    "孩子是否能主動提出合乎邏輯的原因或兩種替代解法",
                    "面臨遊戲規則調整或輸贏落差時，彈性轉換心態的能力",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子遇到學習困難或規則變化時，主動嘗試解決方法與調節挫折的表現。",
            },
            {
                "theme": "數量加減概念與符號認讀萌發",
                "duration_minutes": 25,
                "activity_title": "超市結帳小老闆",
                "materials": ["家中食物或玩具貼上 1 到 5 元標籤", "1 元硬幣道具 10 個", "購物清單圖卡"],
                "steps": [
                    "寫一張圖文並茂的簡易購物清單（例如：蘋果 2 元、牛奶 3 元），請孩子擔任結帳老闆。",
                    "計算兩樣東西合起來要付幾個 1 元硬幣，用實物點數感受合起來與找錢概念。",
                    "請孩子練習辨認自己的姓名標籤與常見標誌（出口、男女廁、停車符號），建立生活符號覺識。",
                ],
                "observation_checkpoints": [
                    "在 10 以內實物點數與簡單合併計算的正確度",
                    "對自己名字及常見生活文字符號的辨識興趣與記住程度",
                ],
                "teacher_feedback_prompt": "請協助觀察孩子在團討及學習區對數概念應用與符號認讀的入小學準備度。",
            },
        ],
        "社會情緒與互動": [
            {
                "theme": "同理心與他人視角理解（心智理論）",
                "duration_minutes": 25,
                "activity_title": "角色心情猜猜看小劇場",
                "materials": ["兩隻玩偶", "簡易生活情境卡（例如：冰淇淋掉到地上、找不到媽媽）"],
                "steps": [
                    "演出短劇：小兔子的冰淇淋掉在地上，問孩子「你覺得小兔子現在心裡感覺怎麼樣？臉會是什麼表情？」。",
                    "進一步引導「如果你是他的好朋友，你可以對他說什麼或幫他做什麼？」，練習換位思考。",
                    "回顧今天在幼兒園發生的事，試著猜猜看老師或同學當時為什麼開心或生氣。",
                ],
                "observation_checkpoints": [
                    "孩子是否能正確解讀他人表情與情境背後的情緒原因",
                    "能否想出適當的安慰話語或友善協助行為",
                ],
                "teacher_feedback_prompt": "請老師觀察孩子在同儕互動中察覺他人感受、合作協商與遵守社交界線的狀況。",
            },
            {
                "theme": "團體衝動控制與情緒自我調節",
                "duration_minutes": 25,
                "activity_title": "紅綠燈煞車小超人",
                "materials": ["紅色、黃色、綠色色紙各一張", "軟球或積木"],
                "steps": [
                    "家長舉起綠燈牌時孩子可以自由移動拿積木，舉起黃燈放慢動作，舉起紅燈必須立刻像雕像一樣定住不動。",
                    "練習當很想立刻動手或搶話時，在心裡先默數「1、2、3 煞車！」，把衝動轉化為等待。",
                    "遊戲後分享剛才聽到紅燈卻想繼續動的時候身體是什麼感覺，建立身體覺察。",
                ],
                "observation_checkpoints": [
                    "聽到停下訊號時抑制身體動作與言語衝動的反應速度",
                    "在興奮情境下重新冷靜回到任務的轉換時間",
                ],
                "teacher_feedback_prompt": "請協助留意孩子在團體活動或排隊等待時，衝動控制與傾聽指令的穩定度。",
            },
        ],
    },
}


def _select_age_band(age_months: int | None) -> str:
    """Map numeric age in months to one of the 5 standard age bands."""
    if age_months is None or not isinstance(age_months, int) or isinstance(age_months, bool):
        return "25-36"
    clamped = max(0, min(72, age_months))
    if clamped <= 12:
        return "0-12"
    if clamped <= 24:
        return "13-24"
    if clamped <= 36:
        return "25-36"
    if clamped <= 48:
        return "37-48"
    return "49-72"


def _collect_priority_domains(
    translated_terms: list[dict[str, Any]],
    parsed_report: dict[str, Any] | None,
) -> list[str]:
    """Rank developmental domains by clinical priority (red flags, confidence, report)."""
    domain_scores: dict[str, float] = {}

    for term in translated_terms or []:
        domain = term.get("domain")
        if domain not in CANONICAL_DOMAINS:
            continue
        weight = float(term.get("confidence", 0.5)) + (1.0 if term.get("red_flag") else 0.0)
        domain_scores[domain] = domain_scores.get(domain, 0.0) + weight

    if parsed_report and parsed_report.get("has_report"):
        for domain in parsed_report.get("detected_domains", []):
            if domain in CANONICAL_DOMAINS:
                domain_scores[domain] = domain_scores.get(domain, 0.0) + 0.8

    ordered = sorted(domain_scores.items(), key=lambda kv: kv[1], reverse=True)
    return [dom for dom, _ in ordered]


def _build_day_schedule(priority_domains: list[str]) -> list[tuple[str, int]]:
    """Determine (target_domain, variant_index) for Days 1..5 without repeating activities."""
    if not priority_domains:
        # Balanced whole-child 5-day coverage across all 5 canonical domains.
        return [(dom, 0) for dom in CANONICAL_DOMAINS]

    if len(priority_domains) == 1:
        primary = priority_domains[0]
        supporting = [d for d in CANONICAL_DOMAINS if d != primary]
        # Days 1 & 3 focus on primary (variant 0, 1); Days 2, 4, 5 reinforce via complementary domains
        return [
            (primary, 0),
            (supporting[0], 0),
            (primary, 1),
            (supporting[1], 0),
            (supporting[2], 0),
        ]

    if len(priority_domains) == 2:
        d1, d2 = priority_domains[0], priority_domains[1]
        d3 = next((d for d in CANONICAL_DOMAINS if d not in (d1, d2)), CANONICAL_DOMAINS[2])
        return [
            (d1, 0),
            (d2, 0),
            (d1, 1),
            (d2, 1),
            (d3, 0),
        ]

    if len(priority_domains) == 3:
        d1, d2, d3 = priority_domains[:3]
        return [
            (d1, 0),
            (d2, 0),
            (d3, 0),
            (d1, 1),
            (d2, 1),
        ]

    # 4 or 5 domains detected
    schedule: list[tuple[str, int]] = [(dom, 0) for dom in priority_domains[:4]]
    if len(priority_domains) >= 5:
        schedule.append((priority_domains[4], 0))
    else:
        schedule.append((priority_domains[0], 1))
    return schedule


def generate_five_day_plan(
    age_months: int,
    translated_terms: list[dict[str, Any]],
    parsed_report: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate a tailored 5-day home early-intervention parent-child plan.

    Always returns exactly 5 daily entries (day 1..5) with duration in [15, 30],
    everyday household materials, >= 3 steps, >= 2 observation checkpoints,
    and a teacher feedback prompt.
    """
    age_band = _select_age_band(age_months)
    band_library = _ACTIVITY_LIBRARY[age_band]
    priority_domains = _collect_priority_domains(translated_terms, parsed_report)
    schedule = _build_day_schedule(priority_domains)

    plan: list[dict[str, Any]] = []
    for day_num, (domain, variant_idx) in enumerate(schedule, start=1):
        variants = band_library[domain]
        template = variants[variant_idx % len(variants)]
        duration = max(15, min(30, int(template["duration_minutes"])))

        plan.append(
            {
                "day": day_num,
                "theme": template["theme"],
                "target_domain": domain,
                "duration_minutes": duration,
                "activity_title": template["activity_title"],
                "materials": list(template["materials"]),
                "steps": list(template["steps"]),
                "observation_checkpoints": list(template["observation_checkpoints"]),
                "teacher_feedback_prompt": template["teacher_feedback_prompt"],
            }
        )

    return plan
