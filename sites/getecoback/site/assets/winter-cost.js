(() => {
  const calculator = document.getElementById('winter-stromkosten');
  if (!calculator) return;
  const watts = calculator.querySelector('#winter-watt');
  const rate = calculator.querySelector('#winter-rate');
  const result = calculator.querySelector('output');
  const currency = new Intl.NumberFormat('de-DE', {style: 'currency', currency: 'EUR'});
  calculator.addEventListener('input', () => {
    const valid = [watts, rate].every(field => Number.isFinite(field.valueAsNumber) && field.validity.valid);
    result.textContent = valid
      ? currency.format(watts.valueAsNumber / 1000 * rate.valueAsNumber) + ' pro Stunde bei voller Leistung.'
      : 'Gib eine gültige Leistung und deinen Strompreis ein.';
  });
})();
