/* billkit workbench — zero-dependency inline SVG icon set.
 * Injected into a single-file, offline workbench: no libraries, no CDN, no build step.
 * Pure vanilla JS, hand-written geometry (Feather/Lucide style). */
(function () {
  'use strict';

  var ATTRS = 'viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"';

  function svg(inner) {
    return '<svg ' + ATTRS + '>' + inner + '</svg>';
  }

  window.WB_ICONS = {
    // 总览 / 仪表盘
    'overview': svg(
      '<rect x="3" y="3" width="7.5" height="9" rx="1"/>' +
      '<rect x="13.5" y="3" width="7.5" height="5" rx="1"/>' +
      '<rect x="13.5" y="11" width="7.5" height="10" rx="1"/>' +
      '<rect x="3" y="15" width="7.5" height="6" rx="1"/>'
    ),
    // 待办 / 勾选框
    'inbox': svg(
      '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/>' +
      '<path d="M8 12.5l2.5 2.5 5.5-6.5"/>'
    ),
    // 交易 / 列表
    'transactions': svg(
      '<line x1="8.5" y1="6" x2="21" y2="6"/>' +
      '<line x1="8.5" y1="12" x2="21" y2="12"/>' +
      '<line x1="8.5" y1="18" x2="21" y2="18"/>' +
      '<circle cx="3.5" cy="6" r="1"/>' +
      '<circle cx="3.5" cy="12" r="1"/>' +
      '<circle cx="3.5" cy="18" r="1"/>'
    ),
    // 账本 / 书
    'ledger': svg(
      '<path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v17.5H6.5A2.5 2.5 0 0 0 4 22z"/>' +
      '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>' +
      '<line x1="8" y1="7" x2="16" y2="7"/>'
    ),
    // 导入 / 上传
    'ingest': svg(
      '<path d="M4 14v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>' +
      '<path d="M12 3v11"/>' +
      '<path d="M8 10l4 4 4-4"/>'
    ),
    // 批次 / 层叠
    'batches': svg(
      '<path d="M12 2.5 2.5 7.5 12 12.5l9.5-5z"/>' +
      '<path d="M2.5 12 12 17l9.5-5"/>' +
      '<path d="M2.5 16.5 12 21.5l9.5-5"/>'
    ),
    // 来源 / 交换箭头
    'sources': svg(
      '<path d="M4 8h13"/>' +
      '<path d="M14.5 4.5 18 8l-3.5 3.5"/>' +
      '<path d="M20 16H7"/>' +
      '<path d="M9.5 12.5 6 16l3.5 3.5"/>'
    ),
    // 报表 / 柱状图
    'reports': svg(
      '<path d="M3 21h18"/>' +
      '<rect x="5" y="14" width="3.5" height="7" rx="0.5"/>' +
      '<rect x="10.5" y="9" width="3.5" height="12" rx="0.5"/>' +
      '<rect x="16" y="17" width="3.5" height="4" rx="0.5"/>'
    ),
    // 智能 / 星形
    'ai': svg(
      '<path d="M12 3l1.9 4.8 4.8 1.9-4.8 1.9L12 16.4l-1.9-4.8L5.3 9.7l4.8-1.9z"/>' +
      '<path d="M19 14.5l.65 1.85 1.85.65-1.85.65-.65 1.85-.65-1.85-1.85-.65 1.85-.65z"/>'
    ),
    // 规则 / 网格
    'rules': svg(
      '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/>' +
      '<rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/>' +
      '<rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/>' +
      '<rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>'
    ),
    // 分类 / 文件夹
    'taxonomy': svg(
      '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5h3.4a2 2 0 0 1 1.6.8L11.8 7H18.5A2.5 2.5 0 0 1 21 9.5V17a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17z"/>'
    ),
    // 导出
    'export': svg(
      '<path d="M4 13v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>' +
      '<path d="M12 14V3"/>' +
      '<path d="M8 7l4-4 4 4"/>'
    ),
    // 导出记录 / 归档
    'exports': svg(
      '<rect x="3" y="3.5" width="18" height="4" rx="1"/>' +
      '<path d="M5 7.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19V7.5"/>' +
      '<path d="M10 12h4"/>'
    ),
    // 设置 / 齿轮
    'settings': svg(
      '<circle cx="12" cy="12" r="3"/>' +
      '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.6 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.6a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'
    ),
    // 数据隐私 / 盾牌
    'data': svg(
      '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/>' +
      '<path d="M9 12l2 2 4-4"/>'
    ),
    // 放大镜
    'search': svg(
      '<circle cx="10.5" cy="10.5" r="6.5"/>' +
      '<line x1="15.5" y1="15.5" x2="20.5" y2="20.5"/>'
    ),
    // 漏斗
    'filter': svg(
      '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>'
    ),
    // 加号
    'plus': svg(
      '<line x1="12" y1="5" x2="12" y2="19"/>' +
      '<line x1="5" y1="12" x2="19" y2="12"/>'
    ),
    // 下载
    'download': svg(
      '<path d="M12 3v13"/>' +
      '<path d="M7 11l5 5 5-5"/>' +
      '<line x1="5" y1="21" x2="19" y2="21"/>'
    ),
    // 向下箭头
    'chevron-down': svg(
      '<path d="M6 9l6 6 6-6"/>'
    ),
    // 向右箭头
    'chevron-right': svg(
      '<path d="M9 6l6 6-6 6"/>'
    ),
    // 关闭 / x
    'close': svg(
      '<line x1="6" y1="6" x2="18" y2="18"/>' +
      '<line x1="18" y1="6" x2="6" y2="18"/>'
    ),
    // 对勾
    'check': svg(
      '<path d="M4.5 12.5l5 5 10-11"/>'
    ),
    // 警告三角
    'alert': svg(
      '<path d="M12 3.5 21.5 20H2.5z"/>' +
      '<line x1="12" y1="10" x2="12" y2="14.5"/>' +
      '<line x1="12" y1="17.5" x2="12" y2="17.51"/>'
    ),
    // 三个点 / 更多
    'more': svg(
      '<line x1="5" y1="12" x2="5.01" y2="12"/>' +
      '<line x1="12" y1="12" x2="12.01" y2="12"/>' +
      '<line x1="19" y1="12" x2="19.01" y2="12"/>'
    ),
    // 上箭头
    'arrow-up': svg(
      '<line x1="12" y1="19" x2="12" y2="5"/>' +
      '<path d="M6 11l6-6 6 6"/>'
    ),
    // 下箭头
    'arrow-down': svg(
      '<line x1="12" y1="5" x2="12" y2="19"/>' +
      '<path d="M6 13l6 6 6-6"/>'
    ),
    // 垃圾桶
    'trash': svg(
      '<line x1="4" y1="6.5" x2="20" y2="6.5"/>' +
      '<path d="M9 6.5V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v1.5"/>' +
      '<path d="M6 6.5l1 13a1 1 0 0 0 1 1h8a1 1 0 0 0 1-1l1-13"/>' +
      '<line x1="10" y1="10.5" x2="10" y2="17"/>' +
      '<line x1="14" y1="10.5" x2="14" y2="17"/>'
    ),
    // 铅笔 / 编辑
    'edit': svg(
      '<path d="M4 20l4-1L19.5 7.5a2.12 2.12 0 0 0-3-3L5 16z"/>' +
      '<path d="M13.5 5.5l5 5"/>'
    ),
    // 刷新 / 循环
    'refresh': svg(
      '<path d="M20 11a8 8 0 0 0-13.6-5L4 8.5"/>' +
      '<path d="M4 4v4.5h4.5"/>' +
      '<path d="M4 13a8 8 0 0 0 13.6 5L20 15.5"/>' +
      '<path d="M20 20v-4.5h-4.5"/>'
    ),
    // 外链
    'external': svg(
      '<path d="M18 13v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h5"/>' +
      '<path d="M15 3h6v6"/>' +
      '<path d="M10 14 21 3"/>'
    ),
    // 汉堡菜单
    'menu': svg(
      '<line x1="4" y1="7" x2="20" y2="7"/>' +
      '<line x1="4" y1="12" x2="20" y2="12"/>' +
      '<line x1="4" y1="17" x2="20" y2="17"/>'
    )
  };

  // wbIcon(name, size) -> '<svg ...>' full string
  // size defaults to 18. Unknown name: console.warn + return ''.
  window.wbIcon = function (name, size) {
    if (typeof name !== 'string' || !Object.prototype.hasOwnProperty.call(window.WB_ICONS, name)) {
      console.warn('[wbIcon] unknown icon: ' + String(name));
      return '';
    }
    var px = 18;
    if (size != null) {
      var n = Number(size);
      if (isFinite(n) && n > 0) {
        px = n;
      } else {
        console.warn('[wbIcon] invalid size for "' + name + '": ' + String(size) + ' (using 18)');
      }
    }
    var s = String(px);
    return window.WB_ICONS[name].replace('<svg ', '<svg width="' + s + '" height="' + s + '" ');
  };

  // Legacy / convenience alias.
  window.iconSvg = window.wbIcon;
})();

/*
 * WB_ICONS keys (32):
 *   overview, inbox, transactions, ledger, ingest, batches, sources, reports,
 *   ai, rules, taxonomy, export, exports, settings, data, search, filter, plus,
 *   download, chevron-down, chevron-right, close, check, alert, more,
 *   arrow-up, arrow-down, trash, edit, refresh, external, menu
 */
