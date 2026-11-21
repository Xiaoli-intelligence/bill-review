# -*- coding: utf-8 -*-
"""billkit 核心：规则分类、知识库叠加、CSV 读写、统计。

无第三方依赖。导出（xlsx/csv/beancount）在 ``billkit.exporters``。
"""
import csv
from collections import Counter, defaultdict

from .merchant_dict import merchant_lookup
from .income_sources import match_income_source

__all__ = [
    "TAXONOMY", "classify_rows", "read_csv", "write_classified", "compute_stats",
    "src_account", "kw_lookup", "dedupe_rows", "cross_source_dedupe",
    "repair_classification", "is_income_payer", "income_kind", "BANK_REMITTANCE_IN",
    "REMITTANCE_CATS", "is_self_or_platform", "is_org", "cross_source_dedupe_audit",
    "resolve_duplicates",
]

TAXONOMY = ['餐饮','交通出行','购物日用','居住','生活服务','娱乐休闲','医疗健康',
            '教育学习','旅游住宿','人情往来','金融保险','投资理财','转账还款','收入','退款/冲正','业务支出','其他']

PRECISE = {
 '餐饮美食':('餐饮',None),'交通出行':('交通出行',None),'日用百货':('购物日用',None),
 '文化休闲':('娱乐休闲',None),'酒店旅游':('旅游住宿',None),'充值缴费':('生活服务','缴费'),
 '商业服务':('生活服务',None),'生活服务':('生活服务',None),'医疗健康':('医疗健康',None),
 '教育培训':('教育学习',None),'数码电器':('购物日用','数码'),'保险':('金融保险','保险'),
}
TRANSFER = {
 '转账':'账户互转','信用借还':'信用借还','零钱提现':'提现','账户存取':'账户存取',
 '转账到银行卡':'转账','转账红包':'红包','转账-退款':'退款','经营账户提现':'提现',
 '转入零钱通-来自零钱':'账户互转','零钱通转出-到零钱':'账户互转',
 '转入零钱通-来自工商银行(7829)':'账户互转','零钱通转出-到工商银行(7829)':'账户互转',
 '转入日利加':'账户互转','日利加转出':'账户互转',
}
INVEST = {'投资理财':'投资理财'}

# 账户间资金运动（提现/转账/还款/理财申赎/外汇买卖）→ 中性，不计收入/支出。
# 说明：这是"自己名下不同账户/平台/币种之间"的移动，不是消费或收入。
OWN_TRANSFER = {
    # 外汇买卖
    '个人结汇': ('转账还款', '结汇'), '个人购汇': ('转账还款', '购汇'), '预约购汇': ('转账还款', '购汇'),
    # 提现 / 取现 / 账户存取
    '零钱提现': ('转账还款', '提现'), '经营账户提现': ('转账还款', '提现'),
    '微信零钱提现': ('转账还款', '提现'), '余额宝提现': ('转账还款', '提现'),
    'ATM取款': ('转账还款', '取现'), '账户存取': ('转账还款', '账户存取'),
    '数字人民币 兑出': ('转账还款', '数字人民币'), '转账到银行卡': ('转账还款', '转账'),
    # 还款（信用卡 / 花呗借呗 / 信用借还）
    '还款': ('转账还款', '还款'), '花呗借呗还款': ('转账还款', '花呗借呗还款'),
    '信用借还': ('转账还款', '信用借还'), '信用卡还款': ('转账还款', '信用卡还款'),
    # 说明：'他行汇入/汇入汇款/网转/跨行汇款/转账汇款/网联收款/银联入账/银联代付/财付通转账'
    # 属于「汇款/入账」类，方向与是否收入取决于对手方，统一由 REMITTANCE_CATS + 收入来源规则处理。
    # 理财 / 证券 / 货基申赎
    '理财': ('投资理财', '理财'), '基金购买': ('投资理财', '基金'), '基金赎回': ('投资理财', '基金'),
    '申购': ('投资理财', '申购'), '赎回': ('投资理财', '赎回'),
    '朝朝宝转入': ('投资理财', '朝朝宝'), '朝朝宝转出': ('投资理财', '朝朝宝'),
    '银证转账': ('投资理财', '银证'), '银证': ('投资理财', '银证'), '京东金融': ('投资理财', '理财'),
    '投资理财': ('投资理财', ''),
    '转入零钱通-来自零钱': ('投资理财', '零钱通'), '零钱通转出-到零钱': ('投资理财', '零钱通'),
    '转入零钱通-来自工商银行(7829)': ('投资理财', '零钱通'), '零钱通转出-到工商银行(7829)': ('投资理财', '零钱通'),
    '转入日利加': ('投资理财', '日利加'), '日利加转出': ('投资理财', '日利加'), '余额宝': ('投资理财', '余额宝'),
}

# 「汇款/入账」类：方向由适配器符号给出（t=income/expense），是否收入由对手方决定。
# 公司/HR/机构打进来 → 收入（工资/经营；未收录机构→待确认收入复核）；
# 本人名下账户、支付平台（财付通/支付宝/网联/银联…）、个人（亲友往来）→ 中性。
REMITTANCE_CATS = {
    '他行汇入': '他行汇入', '汇入汇款': '汇入汇款', '网转': '网转', '跨行汇款': '跨行汇款',
    '转账汇款': '转账汇款', '网联收款': '网联收款', '银联入账': '银联入账',
    '银联代付': '银联代付', '财付通转账': '财付通转账',
}
# 兼容旧名（既有调用/脚本）
BANK_REMITTANCE_IN = REMITTANCE_CATS

# 判断对手方性质：本人 / 支付平台 / 银行 → 内部划转；公司/机构 → 可能是收入来源。
_SELF_NAMES = ('邓湘雷',)
_PLATFORM_KW = ('财付通', '支付宝', '网联', '银联', '汇付', '平安银行电子商务', '微信', '支付科技',
                '电子商务交易资金', '账户验证', '待清算')
_ORG_SUFFIX = ('有限公司', '有限责任公司', '公司', '集团', '人力资源', '劳务', '事务所',
               '工作室', '中心', '厂', '学院', '大学', '研究院', '经营部', '门市部', '商行')


def _norm(cp):
    return (cp or '').replace(' ', '').replace('\u3000', '').strip()


def is_self_or_platform(cp):
    """本人账户 / 支付平台 / 银行 → 属内部划转，不得计为收入。"""
    s = _norm(cp)
    if not s:
        return True
    if any(x in s for x in _SELF_NAMES):
        return True
    if any(x in s for x in _PLATFORM_KW):
        return True
    if '银行' in s:  # 银行入账多为内部划转/利息，不臆测为收入
        return True
    return False


def is_org(cp):
    s = _norm(cp)
    return any(x in s for x in _ORG_SUFFIX)


def is_income_payer(cp):
    """对手方是否为外部付款方（公司/HR/机构，且非本人/平台/银行）。"""
    return (not is_self_or_platform(cp)) and is_org(cp)


def income_kind(cp):
    """收入二级分类：先查收入来源配置，再按 人力/劳务/薪 兜底工资，其余经营收入。"""
    rule = match_income_source(cp)
    if rule:
        return rule['kind']
    s = _norm(cp)
    if any(x in s for x in ('人力资源', '劳务', '薪')):
        return '工资'
    return '经营收入'


# 理财/利息类痕迹：即便金额是「入账」、对手方是公司，也不应计为收入（多为赎回/收益/结息）。
_INVEST_KW = ('理财', '快赎', '赎回', '申购', '收益', '代销', '结息', '利息', '基金', '分红', '存单', '国债')


def looks_invest_or_interest(*texts):
    s = ''.join(_norm(t) for t in texts)
    return any(k in s for k in _INVEST_KW)


KW = [
 ('企鹅共享','生活服务','充电宝'),('顺丰','生活服务','快递'),('多拉打印','生活服务','其他'),('福柜','生活服务','其他'),
 ('腾讯云','生活服务','云服务'),('腾讯计算机','生活服务','其他'),('联通','生活服务','通讯'),
 ('小红书','购物日用','电商'),('微信小店','购物日用','电商'),('云裳物联','购物日用','无人零售'),('象形人类','购物日用','无人零售'),
 ('卖水果','购物日用','超市'),('蔬菜之家','购物日用','超市'),('张冬林食品店','购物日用','超市'),('麦叔的铺子','购物日用','超市'),
 ('新发地','购物日用','生鲜'),('果蔬','购物日用','生鲜'),('生鲜','购物日用','生鲜'),('水果','购物日用','生鲜'),('蔬菜','购物日用','生鲜'),('便民','购物日用','超市'),('7-ELEVEN','购物日用','超市'),('7-11','购物日用','超市'),
 ('猫眼','娱乐休闲','电影'),('彩票','娱乐休闲','其他'),('奥拉文化','娱乐休闲','其他'),('星火保','金融保险','保险'),
 ('枫丹白露','旅游住宿','酒店'),('Cotti','餐饮','咖啡奶茶'),('Nero','餐饮','咖啡奶茶'),('luckin','餐饮','咖啡奶茶'),('瑞幸','餐饮','咖啡奶茶'),
 ('醉面','餐饮','正餐'),('刘大厨','餐饮','正餐'),('小饭桌','餐饮','正餐'),('私书咖','餐饮','咖啡奶茶'),
 ('美团单车','交通出行','单车'),('青桔','交通出行','单车'),('哈啰','交通出行','单车'),
 ('滴滴','交通出行','打车'),('高德打车','交通出行','打车'),('顺风车','交通出行','打车'),('打车','交通出行','打车'),('网约车','交通出行','打车'),
 ('12306','交通出行','火车'),('中国铁路','交通出行','火车'),('中铁','交通出行','火车'),('火车','交通出行','火车'),('高铁','交通出行','火车'),
 ('地铁','交通出行','公共交通'),('轨道交通','交通出行','公共交通'),('一卡通','交通出行','公共交通'),('公交','交通出行','公共交通'),
 ('航空','交通出行','机票'),('机票','交通出行','机票'),('加油','交通出行','加油'),('中石化','交通出行','加油'),('中石油','交通出行','加油'),
 ('充电','交通出行','充电'),('车充','交通出行','充电'),('停车','交通出行','停车'),
 ('美团','餐饮','外卖'),('饿了么','餐饮','外卖'),('拉扎斯','餐饮','外卖'),('肯德基','餐饮','正餐'),('麦当劳','餐饮','正餐'),
 ('老乡鸡','餐饮','正餐'),('湘菜','餐饮','正餐'),('砂锅粥','餐饮','正餐'),('湖南菜','餐饮','正餐'),('涮羊肉','餐饮','正餐'),
 ('餐厅','餐饮','正餐'),('饭店','餐饮','正餐'),('饭馆','餐饮','正餐'),('食堂','餐饮','正餐'),('面馆','餐饮','正餐'),
 ('星巴克','餐饮','咖啡奶茶'),('蜜雪冰城','餐饮','咖啡奶茶'),('沪上阿姨','餐饮','咖啡奶茶'),('喜茶','餐饮','咖啡奶茶'),
 ('霸王茶姬','餐饮','咖啡奶茶'),('茶百道','餐饮','咖啡奶茶'),('古茗','餐饮','咖啡奶茶'),('奶茶','餐饮','咖啡奶茶'),('咖啡','餐饮','咖啡奶茶'),
 ('零食','餐饮','零食'),('便利店','餐饮','零食'),
 ('京东','购物日用','电商'),('淘宝','购物日用','电商'),('天猫','购物日用','电商'),('拼多多','购物日用','电商'),('苏宁','购物日用','电商'),
 ('唯品会','购物日用','电商'),('视频号小店','购物日用','电商'),('快团团','购物日用','电商'),
 ('超市','购物日用','超市'),('永辉','购物日用','超市'),('沃尔玛','购物日用','超市'),('盒马','购物日用','超市'),('华润','购物日用','超市'),
 ('美宜佳','购物日用','超市'),('全家','购物日用','超市'),('罗森','购物日用','超市'),
 ('数码','购物日用','数码'),('电器','购物日用','数码'),('大疆','购物日用','数码'),
 ('穿搭','购物日用','服饰'),('服饰','购物日用','服饰'),('花语','购物日用','家居'),('TheGreenParty','购物日用','家居'),
 ('日用','购物日用',None),('百货','购物日用',None),
 ('房租','居住','房租'),('物业','居住','物业'),('链家','居住','房租'),('贝壳','居住','房租'),
 ('电费','居住','水电燃气'),('水费','居住','水电燃气'),('燃气','居住','水电燃气'),('国家电网','居住','水电燃气'),('自来水','居住','水电燃气'),('供电','居住','水电燃气'),
 ('中国移动','生活服务','通讯'),('中国联通','生活服务','通讯'),('中国电信','生活服务','通讯'),('话费','生活服务','通讯'),
 ('快递','生活服务','快递'),('寄快递','生活服务','快递'),('聚好递','生活服务','快递'),('货拉拉','生活服务','快递'),
 ('寄存','生活服务','其他'),('小铁','生活服务','其他'),('理发','生活服务','其他'),('洗衣','生活服务','其他'),('家政','生活服务','其他'),
 ('充电宝','生活服务','其他'),('怪兽','生活服务','其他'),('小绿人','生活服务','其他'),('缴费','生活服务','缴费'),('充值','生活服务','缴费'),
 ('电影','娱乐休闲','电影'),('影城','娱乐休闲','电影'),('游戏','娱乐休闲','游戏'),('Steam','娱乐休闲','游戏'),
 ('腾讯视频','娱乐休闲','会员订阅'),('爱奇艺','娱乐休闲','会员订阅'),('优酷','娱乐休闲','会员订阅'),('哔哩','娱乐休闲','会员订阅'),
 ('B站','娱乐休闲','会员订阅'),('网易云','娱乐休闲','会员订阅'),('QQ音乐','娱乐休闲','会员订阅'),('会员','娱乐休闲','会员订阅'),
 ('健身','娱乐休闲','运动'),('游泳','娱乐休闲','运动'),
 ('医院','医疗健康','门诊'),('医学中心','医疗健康','门诊'),('药房','医疗健康','药品'),('大药房','医疗健康','药品'),('挂号','医疗健康','门诊'),('体检','医疗健康','体检'),
 ('学费','教育学习','学费'),('培训','教育学习','课程'),
 ('书店','教育学习','书籍'),('当当','教育学习','书籍'),('赛氪','教育学习','课程'),
 ('携程','旅游住宿','酒店机票'),('去哪儿','旅游住宿','酒店机票'),('飞猪','旅游住宿','酒店机票'),('酒店','旅游住宿','酒店'),('民宿','旅游住宿','酒店'),
 ('景区','旅游住宿','门票'),('公园','旅游住宿','门票'),('总统府','旅游住宿','门票'),('滕王阁','旅游住宿','门票'),('天坛','旅游住宿','门票'),('旅游','旅游住宿',None),('租车','旅游住宿','交通'),
 ('红包','人情往来','红包'),('礼金','人情往来','礼金'),('随礼','人情往来','礼金'),('代付','人情往来','代付'),
 ('保险','金融保险','保险'),('手续费','金融保险','手续费'),
 ('余额宝','投资理财','余额宝'),('零钱通','投资理财','零钱通'),('基金','投资理财','基金'),('理财','投资理财','理财'),('股票','投资理财','股票'),('日利加','投资理财','理财'),('雪球','投资理财','理财'),
 ('花呗','转账还款','花呗还款'),('借呗','转账还款','借呗还款'),('还款','转账还款','还款'),('信用卡','转账还款','信用卡还款'),
 ('云快充','交通出行','充电'),('新电途','交通出行','充电'),('特来电','交通出行','充电'),('星星充电','交通出行','充电'),
 ('顺易通','交通出行','停车'),('惠迪','交通出行','打车'),('理想汽车','交通出行','汽车服务'),
 ('中国石油','交通出行','加油'),('中国石化','交通出行','加油'),('大有救援','交通出行','道路救援'),('救援','交通出行','道路救援'),
 ('新时沏','餐饮','咖啡奶茶'),('库迪','餐饮','咖啡奶茶'),('奈雪','餐饮','咖啡奶茶'),('茶颜悦色','餐饮','咖啡奶茶'),
 ('酱香饼','餐饮','小吃'),('鲜肉粉','餐饮','小吃'),('臭豆腐','餐饮','小吃'),('彭满哥','餐饮','小吃'),('友恰味','餐饮','小吃'),('赵一鸣','餐饮','零食'),
 ('百世邻里','购物日用','超市'),('零距离便利','购物日用','超市'),('网批码头','购物日用','超市'),('左邻右舍','购物日用','超市'),
 ('奥拉电竞','娱乐休闲','游戏'),('电竞','娱乐休闲','游戏'),('网咖','娱乐休闲','游戏'),
 ('盛大智印','生活服务','打印'),('盛大印刷','生活服务','打印'),('印刷','生活服务','打印'),('打印','生活服务','打印'),
 ('深度求索','生活服务','软件服务'),('DeepSeek','生活服务','软件服务'),
 ('财政局','生活服务','缴费'),('财政事务中心','生活服务','缴费'),
 ('沪杭甬','交通出行','高速通行'),('高速','交通出行','高速通行'),('能源科技','交通出行','充电'),('浩瀚能源','交通出行','充电'),('广汽能源','交通出行','充电'),
 ('邮政速递','生活服务','快递'),('中国邮政','生活服务','快递'),('交通监控','交通出行','违章'),('交通违章','交通出行','违章'),
]


def kw_lookup(text):
    t = text or ''
    for sub, l1, l2 in KW:
        if sub in t:
            return l1, l2
    return None


def campus_rule(cp, note, cat):
    """校园相关消费规则（在通用关键词之前命中，避免商户名带「大学/店」被误伤）。

    优先级要点：换卡/补卡/工本费、洗澡 要在「校园卡=食堂」之前判断；
    校园卡（含充值）按用户确认「基本只在食堂消费」归餐饮/食堂。
    返回 (L1, L2, conf, by) 或 None；收入不在本函数处理。
    """
    t = (cp or '') + ' ' + (note or '') + ' ' + (cat or '')

    def has(*ks):
        return any(k in t for k in ks)

    cp_is_campus = ('北京林业大学' in (cp or '')) or ('林业大学' in (cp or ''))
    # 换卡 / 补卡 / 卡工本费（如丢卡补办 25 元）
    if has('换卡', '补卡', '补办卡') or (has('工本费', '卡费') and ('校园卡' in t or cp_is_campus)):
        return ('生活服务', '校园卡工本费', 0.85, 'campus')
    # 洗澡 / 浴室 / 澡堂 / 淋浴
    if has('洗澡', '浴室', '澡堂', '淋浴', '洗澡水'):
        return ('生活服务', '洗浴', 0.85, 'campus')
    # 直饮水 / 开水
    if has('直饮水', '开水'):
        return ('生活服务', '饮用水', 0.8, 'campus')
    # 校园卡（含充值）→ 食堂（用户确认基本只在食堂消费）
    if '校园卡' in t:
        return ('餐饮', '食堂', 0.85, 'campus')
    if '食堂' in t:
        return ('餐饮', '食堂', 0.85, 'campus')
    if has('打印', '复印'):
        return ('教育学习', '打印复印', 0.85, 'campus')
    if has('校医院', '医务室', '校医'):
        return ('医疗健康', '门诊', 0.85, 'campus')
    if has('图书馆', '借阅', '逾期费'):
        return ('教育学习', '图书', 0.8, 'campus')
    if has('校园网', '网费', '网络费'):
        return ('生活服务', '通讯', 0.85, 'campus')
    if has('洗衣', '洗衣机'):
        return ('生活服务', '洗衣', 0.85, 'campus')
    if has('体育馆', '游泳馆', '操场', '健身房') or has('羽毛球', '球馆', '场馆', '网球', '乒乓', '篮球', '足球', '预约场地'):
        return ('娱乐休闲', '运动', 0.85, 'campus')
    if has('学费', '学杂费'):
        return ('教育学习', '学费', 0.9, 'campus')
    if '住宿费' in t:
        return ('居住', '住宿费', 0.9, 'campus')
    if '平台缴费' in t:
        return ('教育学习', '学费', 0.75, 'campus')
    return None


def src_account(src, pm):
    pm = pm or ''
    if src == 'wechat':
        if '工商银行' in pm: return '工商银行'
        if '招商' in pm: return '招商银行'
        if '零钱通' in pm: return '微信零钱通'
        return '微信零钱'
    if src == 'alipay':
        if '花呗' in pm: return '支付宝花呗'
        if '余额宝' in pm: return '支付宝余额宝'
        return '支付宝'
    if src == 'icbc': return '工商银行'
    if src == 'cmb': return '招商银行'
    return src or '其他'


def _amt(v):
    try:
        return abs(float(v or 0))
    except Exception:
        return 0.0


def classify_rows(rows, knowledge=None):
    """四级规则分类 + 知识库叠加。

    knowledge: {merchant: {"l1":..., "l2":..., "count":...}}，用户复核沉淀的商户先验。
    命中顺序：type > PRECISE > 退款 > 转账/neutral > 投资 > 关键词规则 > 知识库 > 同商户先验 > 待分类。
    知识库与同商户先验都在 else 分支触发，关键词规则优先于知识库。
    """
    knowledge = knowledge or {}
    prior = defaultdict(Counter)
    for r in rows:
        c = (r.get('category') or '').strip()
        if c in PRECISE:
            prior[(r.get('counterparty') or '').strip()][PRECISE[c][0]] += 1
    prior_best = {}
    for cp, cnt in prior.items():
        l1, n = cnt.most_common(1)[0]
        if sum(cnt.values()) >= 2 and n / sum(cnt.values()) >= 0.6:
            prior_best[cp] = l1
    out = []
    for r in rows:
        cat = (r.get('category') or '').strip(); cp = (r.get('counterparty') or '').strip()
        note = (r.get('note') or '').strip(); t = (r.get('type') or '').strip()
        amt = _amt(r.get('amount'))
        L1 = L2 = None; conf = 0.0; by = ''
        if t == 'income':
            itext = cp + ' ' + note + ' ' + cat
            L1 = '收入'
            if '退款' in itext:
                L1, L2 = '退款/冲正', '退款'; conf = 0.8; by = 'refund'
            elif ('奖学金' in itext) or ('助学金' in itext) or ('奖助' in itext) or ('资助' in itext):
                L2 = '奖助学金'; conf = 0.9; by = 'type'
            elif ('工资' in itext) or ('薪资' in itext) or ('薪酬' in itext):
                L2 = '工资'; conf = 0.9; by = 'type'
            elif '报销' in itext:
                L2 = '报销'; conf = 0.85; by = 'type'
            elif '利息' in itext:
                L2 = '利息'; conf = 0.9; by = 'type'
            elif '红包' in itext:
                L2 = '红包'; conf = 0.85; by = 'type'
            elif ('经营' in itext) or ('货款' in itext) or ('收款' in itext):
                L2 = '经营'; conf = 0.8; by = 'type'
            elif ('补贴' in itext) or ('补助' in itext):
                L2 = '补助'; conf = 0.85; by = 'type'
            elif ('大学' in itext) or ('学院' in itext) or ('学校' in itext):
                L2 = '奖助学金/补助'; conf = 0.75; by = 'type'
            else:
                L2 = '其他收入'; conf = 0.6; by = 'type'
        elif cat in PRECISE:
            L1, L2 = PRECISE[cat]; conf = 0.95; by = 'cat'
        elif '退款' in cat:
            if '红包' in cat or '红包' in cp:
                L1, L2 = '退款/冲正', '红包退款'; conf = 0.85; by = 'refund'
            else:
                hit = kw_lookup(cat)
                if hit: L1, L2 = hit[0], '退款'; conf = 0.8; by = 'refund'
                else: L1, L2 = '退款/冲正', None; conf = 0.6; by = 'refund'
        elif cat == '转账':
            L1, L2 = '人情往来', '转账'; conf = 0.8; by = 'rule'
        elif cat == '群收款':
            L1, L2 = '人情往来', '群收款'; conf = 0.8; by = 'rule'
        elif cat in TRANSFER or t == 'neutral':
            L1 = '转账还款'; L2 = TRANSFER.get(cat, '账户互转'); conf = 0.85; by = 'transfer'
        elif cat in INVEST:
            L1 = '投资理财'; L2 = None; conf = 0.9; by = 'invest'
        else:
            cr = campus_rule(cp, note, cat)
            if cr:
                L1, L2, conf, by = cr
            else:
                md = merchant_lookup(cp + ' ' + note + ' ' + cat)
                hit = None if md else kw_lookup(cp + ' ' + note + ' ' + cat)
                if md:
                    L1, L2 = md; conf = 0.85; by = 'dict'
                elif hit:
                    L1, L2 = hit; conf = 0.7; by = 'rule'
                elif ('北京林业大学' in cp) or ('林业大学' in cp):
                    # 校园机构无其它线索的兜底：按校园卡≈食堂
                    L1, L2 = '餐饮', '食堂'; conf = 0.6; by = 'campus'
                elif cp and cp in knowledge:
                    kb = knowledge[cp] or {}
                    L1 = kb.get('l1') or '其他'; L2 = kb.get('l2') or ''
                    cnt = int(kb.get('count', 1) or 1)
                    conf = 0.9 if cnt >= 2 else 0.8
                    by = 'knowledge'
                elif cp in prior_best:
                    L1, L2 = prior_best[cp], None; conf = 0.6; by = 'prior'
                else:
                    L1, L2 = '其他', '待分类'; conf = 0.2; by = 'none'
        need = (by == 'none') or (conf < 0.6)
        force_neutral = False
        if cat in OWN_TRANSFER:
            L1, L2 = OWN_TRANSFER[cat]
            conf = 0.9
            by = 'invest' if L1 == '投资理财' else 'transfer'
            need = False
            force_neutral = True
        elif cat in REMITTANCE_CATS:
            # 汇款/入账类：按方向 + 对手方判定。
            # 入账且对手方是外部付款方 → 收入（已收录→具体分类；未收录→待确认收入复核）；
            # 其余（出账、本人、平台、个人往来）→ 中性。
            if t == 'income' and is_income_payer(cp) and not looks_invest_or_interest(note, cat):
                rule = match_income_source(cp)
                if rule:
                    L1, L2 = '收入', rule['kind']
                    conf = 0.9
                    by = 'income-source'
                    need = False
                else:
                    L1, L2 = '收入', '待确认收入'
                    conf = 0.6
                    by = 'income-source'
                    need = True
            else:
                L1, L2 = '转账还款', REMITTANCE_CATS[cat]
                conf = 0.85
                by = 'transfer'
                need = False
                force_neutral = True
        rr = dict(r)
        rr.update(purpose_l1=L1, purpose_l2=L2 or '', confidence=round(conf, 2),
                  classify_by=by, needs_review='1' if need else '0', amount_abs=amt,
                  account=src_account(r.get('source'), r.get('payment_method')))
        if force_neutral:
            rr['type'] = 'neutral'
        out.append(rr)
    return out


def read_csv(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def _cols(rows, extra):
    base = []
    for r in rows:
        for k in r.keys():
            if k not in base: base.append(k)
    for e in extra:
        if e not in base: base.append(e)
    return base


CLS_EXTRA = ['purpose_l1','purpose_l2','confidence','classify_by','needs_review','account']


def write_classified(rows, outdir):
    import os
    path = os.path.join(outdir, 'classified.csv')
    cols = _cols(rows, CLS_EXTRA)
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for r in rows: w.writerow(r)
    return path


# 支付通道/清算方关键词：银行流水里的这类对手方 = 微信/支付宝等钱包的卡扣记账，必与钱包账单重叠。
_CHANNEL_KW = ('财付通', '支付宝', '微信转账', '微信红包', '网联', '银联', '快捷支付', '支付科技', '汇付',
               '电子商务交易资金', '待清算', '滴滴支付技术', '三快在线', '骑安科技', '滴滴出行', '美团支付',
               '通联', '富友', '连连', '支付服务', '微众银行', '中金支付', '易宝支付')
# 商户品牌词：银行与钱包两侧对手名不同，但含同一品牌词即视为同一笔。
_MERCHANT_TOKENS = ('小店', '拼多多', '麦当劳', '瑞幸', '滴滴', '美团', '铁路', '星巴克', '海底捞',
                    '肯德基', '淘宝', '京东', '天猫', '盒马', '永辉', '沃尔玛', '屈臣氏', '名创优品', '肯德')


def _is_channel_cp(cp):
    s = _norm(cp)
    return any(k in s for k in _CHANNEL_KW)


def _cp_related(a, b):
    a, b = _norm(a), _norm(b)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    return any(t in a and t in b for t in _MERCHANT_TOKENS)


def _same_source_key(r):
    """同源去重键：优先交易单号；无单号用 (时间,金额,类型,对手方) 签名。"""
    src = r.get('source')
    tid = (r.get('transaction_id') or '').strip()
    if tid:
        return ('tid', src, tid)
    return ('sig', src, (r.get('datetime') or '')[:19], round(_amt(r.get('amount')), 2),
            r.get('type'), (r.get('counterparty') or '').strip())


def resolve_duplicates(rows, day_tolerance=1):
    """分层去重：**默认只自动删除高置信重复**，模糊的保留并报告，绝不误删真账。

    第 1 层 同源精确重复：同一 (source, 交易单号) 或 (时间,金额,类型,对手方) 出现多次
              （典型：相邻两期导出文件有重叠）→ 删后续。
    第 2 层 跨源卡扣重复：银行行（icbc/cmb）与钱包行（wechat/alipay）金额相同、日期相近、
              同为 支出/收入；且满足——
                · 银行对手方是支付通道/清算方（财付通/支付宝/网联/银联/滴滴支付技术…）→ 高置信，删银行行；
                · 或两侧对手方同品牌（名称互相包含 / 同品牌词，如 拼多多、麦当劳、视频号小店≈微信小店）→ 删银行行；
                · 否则判为**模糊**：不删，进 ambiguous 交人工复核（多半是同额同日的巧合，删了就错）。

    返回 (kept, report)：
      report = {'removed':[{…,_dup_tier}], 'ambiguous':[{…,_dup_of}], 'stats':{auto_count/auto_amount/ambiguous_count/…}}
    幂等：对已去重的数据再跑，removed 为空。
    """
    from datetime import date

    def _d(s):
        try:
            return date(int(s[:4]), int(s[5:7]), int(s[8:10]))
        except Exception:
            return None

    rows = list(rows)
    # 第 1 层：同源精确重复
    seen = set()
    stage = []
    removed = []
    for r in rows:
        k = _same_source_key(r)
        if k in seen:
            rr = dict(r)
            rr['_dup_tier'] = 'same_source'
            removed.append(rr)
            continue
        seen.add(k)
        stage.append(r)

    # 第 2 层：跨源卡扣重复
    wallet = ('wechat', 'alipay')
    bank = ('icbc', 'cmb')
    widx = defaultdict(list)
    for r in stage:
        if r.get('source') in wallet and r.get('type') in ('expense', 'income'):
            a = round(_amt(r.get('amount')), 2)
            d = _d(r.get('datetime') or '')
            if a > 0 and d:
                widx[(a, r.get('type'))].append((d, r))
    kept = []
    ambiguous = []
    for r in stage:
        matched = None
        if (r.get('source') in bank and r.get('type') in ('expense', 'income')
                and _amt(r.get('amount')) > 0 and _d(r.get('datetime') or '')):
            a = round(_amt(r.get('amount')), 2)
            d = _d(r.get('datetime') or '')
            for wd, wr in widx.get((a, r.get('type')), []):
                if abs((d - wd).days) <= day_tolerance:
                    matched = wr
                    break
        if matched is not None:
            rr = dict(r)
            rr['_dup_of'] = {'source': matched.get('source'), 'counterparty': matched.get('counterparty'),
                             'datetime': matched.get('datetime'), 'amount': matched.get('amount')}
            if _is_channel_cp(r.get('counterparty')):
                rr['_dup_tier'] = 'cross_channel'
                removed.append(rr)
                continue
            if _cp_related(r.get('counterparty'), matched.get('counterparty')):
                rr['_dup_tier'] = 'cross_merchant'
                removed.append(rr)
                continue
            rr['_dup_tier'] = 'ambiguous'
            ambiguous.append(rr)
        kept.append(r)

    def _sum(lst):
        return round(sum(_amt(x.get('amount')) for x in lst), 2)

    report = {
        'removed': removed,
        'ambiguous': ambiguous,
        'stats': {
            'auto_count': len(removed), 'auto_amount': _sum(removed),
            'ambiguous_count': len(ambiguous), 'ambiguous_amount': _sum(ambiguous),
            'by_tier': dict(Counter(x['_dup_tier'] for x in removed)),
        },
    }
    return kept, report


def cross_source_dedupe_audit(rows, bank=('icbc', 'cmb'), wallet=('wechat', 'alipay'), days=1):
    """跨源去重（可审计）：返回 (保留行, 被自动删除的行列表[含 _dup_tier/_dup_of])。

    内部用分层 resolve_duplicates：只自动删除高置信重复，模糊的保留（不在此返回）。
    """
    kept, rep = resolve_duplicates(rows, day_tolerance=days)
    return kept, rep['removed']


def cross_source_dedupe(rows, bank=('icbc', 'cmb'), wallet=('wechat', 'alipay'), days=1):
    """跨源去重（返回 保留行, 自动删除数）。规则见 resolve_duplicates。"""
    kept, dropped = cross_source_dedupe_audit(rows, bank=bank, wallet=wallet, days=days)
    return kept, len(dropped)


def _adapter_direction(r):
    """从适配器原始记录恢复资金方向（income/expense），恢复不了返回 None。

    银行（icbc/cmb）取带符号金额；微信/支付宝取「收/支」。'他行汇入/汇入汇款'
    语义上一定是入账，直接按 income 处理（防止个别导出符号异常）。
    """
    cat = (r.get('category') or '').strip()
    if cat in ('他行汇入', '汇入汇款'):
        return 'income'
    import json
    try:
        o = json.loads(r.get('original_record') or '{}')
    except Exception:
        o = {}
    src = r.get('source')
    if src in ('icbc', 'cmb'):
        k = '收入/支出金额' if src == 'icbc' else '交易金额'
        v = o.get(k)
        if v is None:
            return None
        s = str(v).replace(',', '').replace(' ', '').strip()
        return 'expense' if (s.startswith('-') or s.startswith('−')) else 'income'
    if src in ('wechat', 'alipay'):
        sb = (o.get('收/支') or '').strip()
        return 'income' if sb == '收入' else ('expense' if sb == '支出' else None)
    return None


def repair_classification(rows, knowledge=None):
    """修复已入库/已分类数据里「汇款/入账」类被判成中性的口径错误（幂等，可反复跑）。

    对 category ∈ REMITTANCE_CATS 的行，用适配器方向 + 对手方重判：
      - 入账且外部付款方（公司/HR/机构）→ 收入（已收录→具体分类；未收录→待确认收入复核）；
      - 出账 / 本人 / 平台 / 个人 → 中性（账户互转 / 往来款）。
    返回 (rows, 改动数)。
    """
    changed = 0
    for i, r in enumerate(rows):
        cat = (r.get('category') or '').strip()
        if cat not in REMITTANCE_CATS:
            continue
        cp = (r.get('counterparty') or '').strip()
        direction = _adapter_direction(r)
        rr = dict(r)
        if direction == 'income' and is_income_payer(cp) and not looks_invest_or_interest(r.get('note'), cat):
            rule = match_income_source(cp)
            if rule:
                new = ('income', '收入', rule['kind'], 0.9, 'income-source', '0')
            else:
                new = ('income', '收入', '待确认收入', 0.6, 'income-source', '1')
        else:
            new = ('neutral', '转账还款', REMITTANCE_CATS[cat], 0.85, 'transfer', '0')
        cur = (rr.get('type'), rr.get('purpose_l1'), rr.get('purpose_l2'))
        if cur != (new[0], new[1], new[2]):
            rr.update(type=new[0], purpose_l1=new[1], purpose_l2=new[2],
                      confidence=new[3], classify_by=new[4], needs_review=new[5])
            rows[i] = rr
            changed += 1
    return rows, changed


def dedupe_rows(rows):
    """跨渠道去重：同一 (时间, 金额, 类型, 对手方) 只保留首现。

    用于同一笔账被多渠道重复导出、或与已导入数据重复的场景。返回 (kept, removed)。
    """
    seen = set(); kept = []; removed = 0
    for r in rows:
        k = ((r.get('datetime') or '')[:19], '%.2f' % _amt(r.get('amount')),
             (r.get('type') or '').strip(), (r.get('counterparty') or '').strip())
        if k in seen:
            removed += 1
            continue
        seen.add(k); kept.append(r)
    return kept, removed


def compute_stats(rows):
    def _truthy(v):
        return v in (True, 1, '1', 'true', 'True', 'yes')
    rq = [r for r in rows if _truthy(r.get('needs_review'))]
    return {
        'total': len(rows), 'review': len(rq), 'auto': len(rows) - len(rq),
        'review_pct': round(len(rq) * 100 / max(len(rows), 1), 1),
        'auto_pct': round((len(rows) - len(rq)) * 100 / max(len(rows), 1), 1),
        'by_method': dict(Counter(r.get('classify_by') for r in rows)),
        'by_purpose': dict(Counter(r.get('purpose_l1') for r in rows)),
    }
