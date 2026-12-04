const spendingForm = document.getElementById('spending-form');
const descriptionInput = document.getElementById('description-input');
const spendingInput = document.getElementById('spending-input');
const categorySelect = document.getElementById('category-select');
const spendingList = document.getElementById('spending-list');
const totalSpendingAmount = document.getElementById('total-spending-amount');
const topCategories = document.getElementById('top-categories');
const currency = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
});

let totalCents = 0;
const categoryTotals = new Map();

function updateTopCategories() {
    const topThree = [...categoryTotals.entries()]
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3);

    topCategories.replaceChildren(...topThree.map(([category, cents], index) => {
        const item = document.createElement('p');
        item.textContent = `${index + 1}. ${category}: ${currency.format(cents / 100)}`;
        return item;
    }));
}

spendingForm.addEventListener('submit', (event) => {
    event.preventDefault();

    const description = descriptionInput.value.trim();
    const amountCents = Math.round(Number(spendingInput.value) * 100);
    const category = categorySelect.value;
    if (!description || !category || !Number.isSafeInteger(amountCents) || amountCents === 0) return;

    document.getElementById('spending-empty')?.remove();

    const item = document.createElement('li');
    item.className = 'spending-entry';

    const descriptionText = document.createElement('span');
    descriptionText.className = 'entry-description';
    descriptionText.textContent = description;

    const amountText = document.createElement('span');
    amountText.className = 'entry-amount';
    amountText.textContent = currency.format(amountCents / 100);
    amountText.classList.toggle('negative-entry', amountCents < 0);

    item.append(descriptionText, amountText);
    spendingList.prepend(item);

    totalCents += amountCents;
    totalSpendingAmount.textContent = currency.format(totalCents / 100);
    totalSpendingAmount.classList.toggle('negative-entry', totalCents < 0);
    categoryTotals.set(category, (categoryTotals.get(category) ?? 0) + amountCents);
    updateTopCategories();

    spendingForm.reset();
    descriptionInput.focus();
});
