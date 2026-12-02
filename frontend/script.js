const spendingForm = document.getElementById('spending-form');
const spendingInput = document.getElementById('spending-input');
const spendingList = document.getElementById('spending-list');
const totalSpendingAmount = document.getElementById('total-spending-amount');
const currency = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
});

let totalCents = 0;

spendingForm.addEventListener('submit', (event) => {
    event.preventDefault();

    const amountCents = Math.round(Number(spendingInput.value) * 100);
    if (!Number.isSafeInteger(amountCents) || amountCents === 0) return;

    document.getElementById('spending-empty')?.remove();

    const item = document.createElement('li');
    item.textContent = currency.format(amountCents / 100);
    item.classList.toggle('negative-entry', amountCents < 0);
    spendingList.appendChild(item);

    totalCents += amountCents;
    totalSpendingAmount.textContent = currency.format(totalCents / 100);


    spendingForm.reset();
    spendingInput.focus();
});
