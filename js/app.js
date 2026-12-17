/* app.js —— 路由、启动、主题 */
(function (global) {
  'use strict';
  var App = global.App, U = App.util, store = App.store;
  var ROUTES = { home: '首页', practice: '刷题', exam: '考试', plan: '复习计划', review: '智能复习', essay: '大题专项', bank: '题库', wrong: '错题本', fav: '收藏', stats: '统计', settings: '设置' };

  function routeName() {
    var h = (location.hash || '').replace(/^#\/?/, '');
    var name = h.split('/')[0] || 'home';
    return ROUTES[name] ? name : 'home';
  }

  /* 让胶囊指示器滑到当前标签上 */
  function movePill(container, pill, activeEl, animate) {
    if (!container || !pill) return;
    if (!activeEl) { pill.classList.remove('ready'); return; }
    var cr = container.getBoundingClientRect();
    var r = activeEl.getBoundingClientRect();
    if (!r.width) { pill.classList.remove('ready'); return; }
    if (!animate) {
      pill.classList.add('no-anim');
      // 强制回流，避免首帧也走渐变
      void pill.offsetWidth;
    }
    pill.style.width = r.width + 'px';
    pill.style.height = r.height + 'px';
    pill.style.transform = 'translate(' + (r.left - cr.left) + 'px,' + (r.top - cr.top) + 'px)';
    pill.classList.add('ready');
    if (!animate) {
      requestAnimationFrame(function () { pill.classList.remove('no-anim'); });
    }
  }

  function ensurePill(container, cls) {
    var pill = container.querySelector('.' + cls);
    if (!pill) {
      pill = document.createElement('i');
      pill.className = cls;
      container.insertBefore(pill, container.firstChild);
    }
    return pill;
  }

  var navPillDone = false;

  function highlightNav(name) {
    U.$$('.nav [data-nav]').forEach(function (a) {
      a.classList.toggle('active', a.getAttribute('data-nav') === name);
    });
    var map = { bank: 'home', wrong: 'practice', fav: 'practice' };
    var tab = map[name] || name;
    U.$$('.tabbar [data-nav]').forEach(function (a) {
      a.classList.toggle('active', a.getAttribute('data-nav') === tab);
    });

    // 顶部导航的小圈
    var nav = document.querySelector('.nav');
    if (nav) {
      var act = nav.querySelector('a.active');
      movePill(nav, ensurePill(nav, 'nav-pill'), act, navPillDone);
      navPillDone = true;
    }
    // 手机底部导航的小圈
    var bar = document.querySelector('.tabbar');
    if (bar && bar.getBoundingClientRect().width > 0) {
      var act2 = bar.querySelector('a.active');
      movePill(bar, ensurePill(bar, 'tab-pill'), act2, true);
    }
  }

  App.render = function () {
    var name = routeName();
    // 每次渲染换一个新的 #view 节点，避免事件监听器叠加
    var old = document.getElementById('view');
    var view = old.cloneNode(false);
    old.parentNode.replaceChild(view, old);
    var fn = App.views && App.views[name];
    var r;
    try {
      r = fn ? fn() : null;
    } catch (err) {
      console.error(err);
      view.innerHTML = '<div class="page"><div class="alert alert-warn">页面渲染出错：' + U.esc(err.message || err) + '</div></div>';
      return;
    }
    if (!r) {
      view.innerHTML = '<div class="page">' + App.ui.empty('页面不存在', '', '<a class="btn btn-primary" href="#/home">回首页</a>') + '</div>';
      return;
    }
    view.innerHTML = r.html;
    // 换页时才播放入场动画；同一页内重绘不重播，避免闪烁
    if (App.lastRoute !== name) {
      view.classList.add('route-in');
      setTimeout(function () { view.classList.remove('route-in'); }, 700);
    }
    App.lastRoute = name;
    if (r.mount) {
      try { r.mount(view); } catch (err) { console.error(err); }
    }
    highlightNav(name);
    App.applyFocus(name);          // 只在这页是刷题时才保持专注
    document.title = ROUTES[name] + ' · 智题';
    window.scrollTo({ top: 0, behavior: 'auto' });
    if (App.motion) {
      try { App.motion.page(view); } catch (err) { console.error(err); }
    }
  };

  /* 视觉氛围（胶片颗粒 + 暗角）单独开关，随时可以关掉 */
  App.applyFx = function () {
    var on = store.settings.grain !== false;
    document.documentElement.setAttribute('data-fx', on ? 'on' : 'off');
  };
  /* 多套皮肤：id / 名称 / 一句话 / 深色标记 / 色板 */
  App.THEMES = [
    { id: 'aurora', name: '极光', desc: '明亮玻璃 · 默认', dark: false, sw: ['#5b54f0', '#8b5cf6', '#22d3ee'] },
    { id: 'midnight', name: '深空', desc: '夜里刷题不刺眼', dark: true, sw: ['#818cf8', '#a78bfa', '#0b1020'] },
    { id: 'paper', name: '暖纸', desc: '书卷气 · 衬线字', dark: false, sw: ['#b45309', '#d97706', '#f2ebdf'] },
    { id: 'mint', name: '薄荷', desc: '清新绿', dark: false, sw: ['#0d9488', '#84cc16', '#e9f4ef'] },
    { id: 'cyber', name: '霓虹', desc: '赛博夜色', dark: true, sw: ['#22d3ee', '#f472b6', '#06050e'] },
    { id: 'glass', name: '玻璃', desc: '玻璃拟态 · 弥散彩底', dark: false, sw: ['#8b5cf6', '#22d3ee', '#f472b6'] },
    { id: 'liquid', name: '液态玻璃', desc: '折射高光 · 流动光泽', dark: false, sw: ['#6d5efc', '#a855f7', '#22d3ee'] },
    { id: 'mono', name: '素白', desc: '极简黑白', dark: false, sw: ['#18181b', '#71717a', '#f4f4f2'] }
  ];
  App.themeOf = function (id) {
    for (var i = 0; i < App.THEMES.length; i++) if (App.THEMES[i].id === id) return App.THEMES[i];
    return App.THEMES[0];
  };
  /* 兼容老数据：light → 极光，dark → 深空 */
  function normalizeTheme(t) {
    if (t === 'dark') return 'midnight';
    if (t === 'light' || !t) return 'aurora';
    return t;
  }


  /* 当前实际生效的主题 id（昼夜 / 跟随系统时也要算对） */
  App.themeId = function () {
    return normalizeTheme(store.settings.theme);
  };
  App.applyTheme = function () {
    var id = App.themeId();
    var th = App.themeOf(id);
    var root = document.documentElement;
    root.setAttribute('data-theme', th.id);
    root.setAttribute('data-dark', th.dark ? '1' : '0');
    var btn = document.getElementById('btn-theme');
    if (btn) btn.textContent = th.dark ? '☀' : '◐';
  };

  /* 顶栏按钮：亮 ↔ 暗 之间来回切 */
  App.toggleTheme = function () {
    var cur = App.themeOf(App.themeId());
    store.settings.theme = cur.dark ? 'aurora' : 'midnight';
    store.saveSettings();
    App.applyTheme();
  };

  /* 专注模式：只留题目 */
  /* 专注模式只在刷题页生效，离开就恢复顶栏，避免"卡没" */
  App.applyFocus = function (route) {
    var on = !!store.settings.focus;
    if (route && route !== 'practice') on = false;
    document.documentElement.setAttribute('data-focus', on ? '1' : '0');
  };
  /* 动效强度：full / soft / off */
  App.applyMotion = function () {
    var m = store.settings.motion || 'full';
    document.documentElement.setAttribute('data-motion', m);
    if (App.motion) App.motion.enabled = (m !== 'off');
  };

  /* 字体偏好：auto（跟主题）/ serif / mono */
  App.applyFontFamily = function () {
    var f = store.settings.fontFamily || 'auto';
    document.documentElement.setAttribute('data-fontmode', f);
  };
  App.applyFont = function () {
    var s = store.settings.fontScale || 1;
    document.documentElement.style.setProperty('--qscale', s);
  };

  function boot() {
    store.loadBank();
    App.applyTheme();
    App.applyFx();
    App.applyFocus();
    App.applyMotion();
    App.applyFontFamily();
    App.applyFont();


    if (!location.hash) location.hash = '#/home';
    App.render();

    // 窗口尺寸变化时重新摆一下小圈（不播放动画）
    var pillTimer = null;
    window.addEventListener('resize', function () {
      clearTimeout(pillTimer);
      pillTimer = setTimeout(function () {
        var nav = document.querySelector('.nav');
        if (nav) movePill(nav, nav.querySelector('.nav-pill'), nav.querySelector('a.active'), false);
        var bar = document.querySelector('.tabbar');
        if (bar && bar.getBoundingClientRect().width > 0) movePill(bar, bar.querySelector('.tab-pill'), bar.querySelector('a.active'), false);
      }, 120);
    });
    window.addEventListener('hashchange', function () { App.render(); });

    // 顶栏：滚动后加深阴影，产生"浮起来"的层次
    var topbar = document.querySelector('.topbar');
    if (topbar) {
      var scrollTick = false;
      var bgShift = -1;
      window.addEventListener('scroll', function () {
        if (scrollTick) return;
        scrollTick = true;
        requestAnimationFrame(function () {
          scrollTick = false;
          var y = window.scrollY || 0;
          topbar.classList.toggle('scrolled', y > 6);
          // 背景极光随滚动轻微下移，制造前后层视差（上限 140px，越滚越慢）
          var v = Math.min(140, y * 0.08);
          if (Math.abs(v - bgShift) > 0.5) {
            bgShift = v;
            document.documentElement.style.setProperty('--bg-shift', v.toFixed(1) + 'px');
          }
        });
      }, { passive: true });
    }

    var themeBtn = document.getElementById('btn-theme');
    if (themeBtn) {
      themeBtn.addEventListener('click', function () { App.toggleTheme(); });
    }

    document.addEventListener('pointerdown', function (e) { if (App.motion && App.motion.ripple) App.motion.ripple(e); }, { passive: true });

    // Esc 一键退出专注模式
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && store.settings.focus &&
          document.documentElement.getAttribute('data-focus') === '1') {
        store.settings.focus = false;
        store.saveSettings();
        App.applyFocus();
        App.render();
      }
    });

    document.addEventListener('keydown', function (e) {
      if (routeName() !== 'practice') return;
      var t = e.target;
      var tag = (t.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select' || t.isContentEditable) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (!App.practiceHotkey) return;
      App.practiceHotkey(e, document.getElementById('view'));
    });

    // 卡片鼠标聚光：把指针位置写进 CSS 变量
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reduce && window.matchMedia && window.matchMedia('(hover: hover)').matches) {
      var pending = false, lastEvt = null;
      document.addEventListener('pointermove', function (e) {
        lastEvt = e;
        if (pending) return;
        pending = true;
        requestAnimationFrame(function () {
          pending = false;
          var t = lastEvt.target;
          var el = t && t.closest ? t.closest('.card, .stat-card, .hero') : null;
          if (!el) return;
          var r = el.getBoundingClientRect();
          el.style.setProperty('--mx', (lastEvt.clientX - r.left).toFixed(0) + 'px');
          el.style.setProperty('--my', (lastEvt.clientY - r.top).toFixed(0) + 'px');
        });
      }, { passive: true });
    }

    // 练习会话恢复提示
    var saved = store.loadSession();
    if (saved && saved.idx > 0 && routeName() === 'home') {
      // 仅在首页给一个入口（已在首页 UI 中体现），这里不打扰
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})(window);
