# -*- coding: utf-8 -*-
"""billkit 核心：规则分类、知识库叠加、CSV 读写、统计。

无第三方依赖。导出（xlsx/csv/beancount）在 ``billkit.exporters``。
"""
import csv
from collections import Counter, defaultdict

__all__ = [
    "TAXONOMY", "classify_rows", "read_csv", "write_classified", "compute_stats",
    "src_account", "kw_lookup", "dedupe_rows",
]

TAXONOMY = ['餐饮','交通出行','购物日用','居住','生活服务','娱乐休闲','医疗健康',
            '教育学习','旅游住宿','人情往来','金融保险','投资理财','转账还款','收入','退款/冲正','其他']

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
        elif cat in TRANSFER or t == 'neutral':
            L1 = '转账还款'; L2 = TRANSFER.get(cat, '账户互转'); conf = 0.85; by = 'transfer'
        elif cat in INVEST:
            L1 = '投资理财'; L2 = None; conf = 0.9; by = 'invest'
        else:
            cr = campus_rule(cp, note, cat)
            if cr:
                L1, L2, conf, by = cr
            else:
                hit = kw_lookup(cp + ' ' + note + ' ' + cat)
                if hit:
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
        rr = dict(r)
        rr.update(purpose_l1=L1, purpose_l2=L2 or '', confidence=round(conf, 2),
                  classify_by=by, needs_review='1' if need else '0', amount_abs=amt,
                  account=src_account(r.get('source'), r.get('payment_method')))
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
    rq = [r for r in rows if r.get('needs_review') == '1']
    return {
        'total': len(rows), 'review': len(rq), 'auto': len(rows) - len(rq),
        'review_pct': round(len(rq) * 100 / max(len(rows), 1), 1),
        'auto_pct': round((len(rows) - len(rq)) * 100 / max(len(rows), 1), 1),
        'by_method': dict(Counter(r.get('classify_by') for r in rows)),
        'by_purpose': dict(Counter(r.get('purpose_l1') for r in rows)),
    }
