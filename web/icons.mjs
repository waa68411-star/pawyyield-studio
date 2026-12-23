const shapes={
  camera:'M3 7h4l2-3h6l2 3h4a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1 M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  heart:'M12 21C8 17 2 13 2 8a5.5 5.5 0 0 1 10-3A5.5 5.5 0 0 1 22 8c0 5-6 9-10 13Z',
  shield:'M12 2 3 6v5q0 7 9 11 9-4 9-11V6z M8 12l3 3 5-6',
  graph:'M4 3v17h17 M9 15v-4m5 4V6m5 9V9',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 5 2l-2 2v1m0 3v.3',
  rays:'M4 11 6 3m3 12L17 6m-4 14 8-2',
  upload:'M12 16V3m-6 6 6-6 6 6 M3 15v4q0 2 2 2h14q2 0 2-2v-4',
  expand:'M4 9V4h5m6 0h5v5m0 6v5h-5M4 15v5h5',
  lock:'M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
  focus:'M4 9V4h5m6 0h5v5m0 6v5h-5M4 15v5h5 M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
  sharp:'M12 3 3 21h18L12 3Z M12 9v12',
  crop:'M6 2v16h16M2 6h16v16M14 10l7-7',
  layers:'M12 2 2 7l10 5 10-5zM2 12l10 5 10-5M2 17l10 5 10-5',
  color:'M12 2q14 15 5 19-5 3-10 0-9-5 5-19Z',
  sparkle:'M10 4q1 8 8 9-7 1-8 9-1-8-8-9 7-1 8-9ZM19 2v6m-3-3h6',
  reset:'M3 4v6h6M3 10a9 9 0 1 1 2 8',
  copy:'M9 9h12v12H9zM5 15H3V3h12v2'
};
export const icon=name=>'<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+shapes[name]+'"/></svg>';
document.querySelectorAll('[data-i]').forEach(el=>el.innerHTML=icon(el.dataset.i));
