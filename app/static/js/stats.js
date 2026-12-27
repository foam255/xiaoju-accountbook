/* 统计页：读取服务端注入的 JSON 并用本地 ECharts 渲染三张图。 */
(function () {
  'use strict';
  var dataEl = document.getElementById('stats-data');
  if (!dataEl || typeof echarts === 'undefined') return;
  var d;
  try {
    d = JSON.parse(dataEl.textContent);
  } catch (err) {
    return;
  }
  var pieEl = document.getElementById('pie-chart');
  var barEl = document.getElementById('bar-chart');
  var lineEl = document.getElementById('line-chart');
  if (!pieEl || !barEl || !lineEl) return;
  var pie = echarts.init(pieEl);
  var bar = echarts.init(barEl);
  var line = echarts.init(lineEl);
  var label = d.focus_type === 'income' ? '收入' : '支出';

  pie.setOption({
    title: { text: label + '分类占比', left: 'center' },
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    series: [{
      type: 'pie',
      radius: ['35%', '65%'],
      data: d.pie.items.length ? d.pie.items : [{ name: '当月暂无数据', value: 0 }]
    }]
  }, true);

  var series = [];
  if (d.bar.visible_types.includes('income')) {
    series.push({ name: '收入', type: 'bar', data: d.bar.income });
  }
  if (d.bar.visible_types.includes('expense')) {
    series.push({ name: '支出', type: 'bar', data: d.bar.expense });
  }
  bar.setOption({
    title: { text: d.bar.visible_types.length === 2 ? '近6个月收支对比' : '近6个月' + label + '趋势' },
    tooltip: { trigger: 'axis' },
    legend: { top: 24 },
    xAxis: { type: 'category', data: d.bar.months },
    yAxis: { type: 'value' },
    series: series
  }, true);

  line.setOption({
    title: { text: label + '每日趋势' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: d.line.days },
    yAxis: { type: 'value' },
    series: [{ name: label, type: 'line', smooth: true, areaStyle: {}, data: d.line.values }]
  }, true);

  window.addEventListener('resize', function () {
    pie.resize();
    bar.resize();
    line.resize();
  });
})();
