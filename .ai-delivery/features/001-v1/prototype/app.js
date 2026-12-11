// 待办清单 原型脚本：数据写死在本文件中，只在内存里模拟，不连后端、不写浏览器存储。
(function () {
  var MAX_LEN = 200; // 待定 R1：标题长度上限

  var SAMPLE = [
    { title: '买牛奶', done: false },
    { title: '给房东转账本月房租', done: true },
    { title: '周五前把季度报告初稿发给王经理', done: false },
    { title: '预约牙医复诊', done: false },
    { title: '还图书馆的书', done: true }
  ];

  function manySample() {
    var base = ['回复邮件', '整理桌面', '交水电费', '跑步 5 公里', '读完一章书', '备份手机照片', '买猫粮', '给妈妈打电话',
      '更新简历', '预订周末餐厅', '洗车', '取快递'];
    var list = [];
    for (var i = 0; i < 48; i++) {
      list.push({ title: base[i % base.length] + (i >= base.length ? '（第 ' + (Math.floor(i / base.length) + 1) + ' 次）' : ''), done: i % 3 === 0 });
    }
    list.splice(5, 0, { title: '这是一条很长的待办标题，用来展示标题较长时在列表中的样子：整理去年全年的发票和报销单据，按月份分好类，扫描成电子版后上传到网盘的“报销”文件夹，并在表格中逐条登记金额与日期', done: false });
    return list;
  }

  var nextId = 1;
  function withIds(arr) {
    return arr.map(function (t) { return { id: nextId++, title: t.title, done: t.done }; });
  }
  function clone(arr) {
    return arr.map(function (t) { return { id: t.id, title: t.title, done: t.done }; });
  }

  var todos = [];
  var saved = [];        // 模拟“浏览器里保存的数据”
  var storageOk = true;  // 模拟浏览器是否能保存

  var $ = function (id) { return document.getElementById(id); };
  var listEl = $('todo-list'), emptyEl = $('empty'), footerEl = $('footer');
  var input = $('title-input'), errEl = $('title-error');

  function persist() { if (storageOk) saved = clone(todos); }

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function render() {
    listEl.innerHTML = todos.map(function (t) {
      return '<li class="todo-item' + (t.done ? ' done' : '') + '" data-id="' + t.id + '">' +
        '<input type="checkbox" ' + (t.done ? 'checked' : '') + ' title="' + (t.done ? '取消完成' : '标为已完成') + '" aria-label="' + (t.done ? '取消完成' : '标为已完成') + '">' +
        '<span class="todo-title">' + escapeHtml(t.title) + '</span>' +
        '<span class="status ' + (t.done ? 'closed' : 'open') + '">' + (t.done ? '已完成' : '未完成') + '</span>' +
        '<button class="del" type="button" title="删除">删除</button>' +
        '</li>';
    }).join('');
    var open = todos.filter(function (t) { return !t.done; }).length;
    emptyEl.hidden = todos.length > 0;
    footerEl.hidden = todos.length === 0;
    $('total').textContent = todos.length;
    $('open').textContent = open;
    $('many-hint').hidden = todos.length < 20;
    $('storage-banner').hidden = storageOk;
  }

  function showError(show) {
    errEl.hidden = !show;
    input.classList.toggle('invalid', show);
  }

  function toast(msg) {
    var el = $('toast');
    el.textContent = msg;
    el.style.display = 'block';
    clearTimeout(toast.t);
    toast.t = setTimeout(function () { el.style.display = 'none'; }, 1800);
  }

  // 添加（AC1、AC2；假设 1：去掉首尾空格，空则不能添加）
  $('add-form').addEventListener('submit', function (e) {
    e.preventDefault();
    var title = input.value.trim();
    if (!title) { showError(true); input.focus(); return; }
    todos.push({ id: nextId++, title: title, done: false }); // 假设 4：新加的排在最后
    persist();
    input.value = '';
    $('title-count').textContent = '0';
    showError(false);
    render();
    listEl.lastElementChild && listEl.lastElementChild.scrollIntoView({ block: 'nearest' });
    input.focus();
  });

  input.addEventListener('input', function () {
    $('title-count').textContent = input.value.length;
    if (input.value.trim()) showError(false);
  });

  // 完成 / 取消完成（AC3、AC4）与删除（AC5）
  listEl.addEventListener('click', function (e) {
    var li = e.target.closest('.todo-item');
    if (!li) return;
    var id = Number(li.getAttribute('data-id'));
    var idx = todos.findIndex(function (t) { return t.id === id; });
    if (idx < 0) return;
    if (e.target.matches('input[type=checkbox]')) {
      todos[idx].done = !todos[idx].done; // 假设 4：位置不变
      persist(); render();
    } else if (e.target.matches('.del')) {
      todos.splice(idx, 1); // 假设 3：直接删除，不确认
      persist(); render();
    }
  });

  // 原型演示：切换场景
  var scenes = {
    normal: function () { storageOk = true; todos = withIds(SAMPLE); showError(false); },
    empty: function () { storageOk = true; todos = []; showError(false); },
    many: function () { storageOk = true; todos = withIds(manySample()); showError(false); },
    required: function () { storageOk = true; todos = withIds(SAMPLE); input.value = '   '; showError(true); },
    storage: function () { storageOk = false; todos = withIds(SAMPLE); showError(false); }
  };

  document.querySelectorAll('.demo-bar [data-scene]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('.demo-bar [data-scene]').forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      input.value = '';
      scenes[btn.getAttribute('data-scene')]();
      $('title-count').textContent = input.value.length;
      saved = clone(todos); // 场景初始数据视为已保存
      render();
    });
  });

  // 原型演示：模拟刷新——列表从“已保存的数据”重新载入（AC6）
  $('demo-refresh').addEventListener('click', function () {
    todos = clone(saved);
    input.value = '';
    $('title-count').textContent = '0';
    showError(false);
    render();
    toast(storageOk ? '已模拟刷新：待办与刷新前一致' : '已模拟刷新：浏览器无法保存，本页的改动已丢失');
  });

  scenes.normal();
  saved = clone(todos);
  render();
})();
