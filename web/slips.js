(async () => {
  const query = new URLSearchParams(location.search);
  const host = query.get('host');
  let state;
  try {
    state = await api('/api/desk?trial=' + Number(query.get('trial')));
    if (!state.trial) throw new Error('This trial does not exist.');
    translate(state.trial.lang, await api('/api/words/' + state.trial.lang));
  } catch (error) {
    $('note').textContent = error.message;
    $('note').className = 'error';
    return;
  }
  const address = `${host}:${state.port}`;
  $('slips').replaceChildren(...state.seats.map(({code}) => {
    const slip = $('slip').content.cloneNode(true);
    slip.querySelector('img').src = `/teacher/qr.svg?host=${host}&code=${code}`;
    const [name, value] = slip.querySelector('.code').children;
    name.textContent = t('Code');
    value.textContent = code;
    const [wifi, open, trouble] = slip.querySelectorAll('li');
    wifi.children[0].textContent = t('Connect to the Wi-Fi');
    wifi.children[1].className = 'wifi';
    open.children[0].textContent = t('Scan the code or open');
    open.children[1].textContent = address;
    trouble.textContent = t('If the page does not open, turn off mobile data.');
    return slip;
  }));
  $('note').textContent = t('The slips lead to {address}. The address can change with the network, so print them while this computer is on the Wi-Fi for the class.', {address});
  const label = () => {
    memory.set('stemezy-wifi', $('wifi').value);
    const secret = $('secret').value && ` (${t('password')}: ${$('secret').value})`;
    for (const node of document.querySelectorAll('.wifi')) node.textContent = ($('wifi').value || '____________') + secret;
  };
  $('wifi').value = memory.get('stemezy-wifi') || '';
  $('wifi').oninput = $('secret').oninput = label;
  label();
  $('print').onclick = () => print();
})();
