import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { Cart } from './cart';
import { CartService } from '../../services/cart.service';

const DUNE = { isbn: '9780441172719', title: 'Dune', price: 18.99, stockQty: 3 };
const EMMA = { isbn: '9780141439587', title: 'Emma', price: 9.5, stockQty: 10 };


/** In-memory localStorage, so tests work on any Node version (Node 25+ has its own localStorage). */
function memoryStorage(): Storage {
  let data: Record<string, string> = {};
  return {
    get length() { return Object.keys(data).length; },
    clear: () => { data = {}; },
    getItem: (key) => (key in data ? data[key] : null),
    setItem: (key, value) => { data[key] = String(value); },
    removeItem: (key) => { delete data[key]; },
    key: (i) => Object.keys(data)[i] ?? null,
  };
}

describe('Cart', () => {
  let component: Cart;
  let fixture: ComponentFixture<Cart>;
  let cart: CartService;
  let el: HTMLElement;

  async function render() {
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
  }

  function button(text: string, index = 0): HTMLButtonElement {
    const found = [...el.querySelectorAll('button')].filter((b) => b.textContent!.includes(text));
    if (!found[index]) throw new Error(`No button "${text}"`);
    return found[index];
  }

  afterEach(() => vi.unstubAllGlobals());

  beforeEach(async () => {
    vi.stubGlobal('localStorage', memoryStorage());
    await TestBed.configureTestingModule({
      imports: [Cart],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    cart = TestBed.inject(CartService);
    fixture = TestBed.createComponent(Cart);
    component = fixture.componentInstance;
    el = fixture.nativeElement;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('says when the cart is empty', async () => {
    await render();
    expect(el.textContent).toContain('Your cart is empty.');
  });

  it('lists each book with its quantity, line price, and the total', async () => {
    cart.add(DUNE, 2);
    cart.add(EMMA);
    await render();
    const rows = el.querySelectorAll('li');
    expect(rows.length).toBe(2);
    expect(rows[0].textContent).toContain('Dune');
    expect(rows[0].textContent).toContain('Qty 2');
    expect(rows[0].textContent).toContain('$37.98');
    expect(el.textContent).toContain('Total: $47.48');
  });

  it('FR-08: Remove takes the book out of the cart', async () => {
    cart.add(DUNE);
    cart.add(EMMA);
    await render();
    button('Remove', 0).click();
    await render();
    expect(el.textContent).not.toContain('Dune');
    expect(el.textContent).toContain('Emma');
    expect(cart.count()).toBe(1);
  });

  it('FR-08: Edit lets the user change the quantity', async () => {
    cart.add(EMMA);
    await render();
    button('Edit').click();
    await render();
    const input = el.querySelector<HTMLInputElement>('input[type=number]')!;
    input.value = '4';
    input.dispatchEvent(new Event('change'));
    button('Done').click();
    await render();
    expect(el.textContent).toContain('Qty 4');
    expect(el.textContent).toContain('Total: $38.00');
  });

  it('FR-07: the quantity box will not go above the stock count', async () => {
    cart.add(DUNE);
    await render();
    button('Edit').click();
    await render();
    const input = el.querySelector<HTMLInputElement>('input[type=number]')!;
    expect(input.max).toBe('3');
    input.value = '10';
    input.dispatchEvent(new Event('change'));
    await render();
    expect(cart.items()[0].quantity).toBe(3);
  });

  it('FR-08: clearing the quantity box does not remove the book', async () => {
    cart.add(EMMA, 2);
    await render();
    button('Edit').click();
    await render();
    const input = el.querySelector<HTMLInputElement>('input[type=number]')!;
    input.value = '';
    input.dispatchEvent(new Event('change'));
    await render();
    expect(cart.items().length).toBe(1);
    expect(cart.items()[0].quantity).toBe(2);
  });

  it('Pay Now goes to checkout', async () => {
    cart.add(DUNE);
    await render();
    const link = [...el.querySelectorAll('a')].find((a) => a.textContent!.includes('Pay Now'))!;
    expect(link.getAttribute('href')).toBe('/checkout');
  });
});
