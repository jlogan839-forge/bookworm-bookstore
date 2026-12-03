import { TestBed } from '@angular/core/testing';
import { CartService } from './cart.service';

/**
 * Cart requirements:
 * FR-03 add a book to the cart, FR-07 can't buy more than is in stock,
 * FR-08 change the quantity or remove a book.
 */
const DUNE = { isbn: '9780441172719', title: 'Dune', price: 18.99, stockQty: 3 };
const EMMA = { isbn: '9780141439587', title: 'Emma', price: 9.5, stockQty: 10 };
const SOLD_OUT = { isbn: '9780000000001', title: 'Sold Out', price: 5, stockQty: 0 };

/** In-memory localStorage */
function memoryStorage(): Storage {
  let data: Record<string, string> = {};
  return {
    get length() {
      return Object.keys(data).length;
    },
    clear: () => {
      data = {};
    },
    getItem: (key) => (key in data ? data[key] : null),
    setItem: (key, value) => {
      data[key] = String(value);
    },
    removeItem: (key) => {
      delete data[key];
    },
    key: (i) => Object.keys(data)[i] ?? null,
  };
}

describe('CartService', () => {
  let cart: CartService;

  function newService(): CartService {
    TestBed.resetTestingModule();
    return TestBed.inject(CartService);
  }

  afterEach(() => vi.unstubAllGlobals());

  beforeEach(() => {
    vi.stubGlobal('localStorage', memoryStorage());
    cart = TestBed.inject(CartService);
  });

  it('starts empty', () => {
    expect(cart.items()).toEqual([]);
    expect(cart.count()).toBe(0);
    expect(cart.subtotal()).toBe(0);
  });

  it('FR-03: adds a book with a quantity of 1', () => {
    cart.add(DUNE);
    expect(cart.items()).toEqual([{ ...DUNE, quantity: 1 }]);
  });

  it('FR-03: adding the same book again raises the quantity instead of adding a second row', () => {
    cart.add(DUNE);
    cart.add(DUNE);
    expect(cart.items().length).toBe(1);
    expect(cart.items()[0].quantity).toBe(2);
  });

  it('FR-07: adding a new book never puts more copies in the cart than are in stock', () => {
    cart.add(DUNE, 5);
    expect(cart.items()[0].quantity).toBe(3);
  });

  it('FR-07: adding the same book again stops at the stock limit', () => {
    cart.add(DUNE, 3);
    cart.add(DUNE);
    expect(cart.items()[0].quantity).toBe(3);
  });

  it('FR-07: does not add a book that is out of stock', () => {
    cart.add(SOLD_OUT);
    expect(cart.items()).toEqual([]);
  });

  it('FR-08: changes the quantity of a book', () => {
    cart.add(EMMA);
    cart.updateQuantity(EMMA.isbn, 4);
    expect(cart.items()[0].quantity).toBe(4);
  });

  it('FR-07/FR-08: a new quantity is capped at the stock count', () => {
    cart.add(DUNE);
    cart.updateQuantity(DUNE.isbn, 99);
    expect(cart.items()[0].quantity).toBe(3);
  });

  it('FR-08: setting the quantity to 0 removes the book', () => {
    cart.add(DUNE);
    cart.updateQuantity(DUNE.isbn, 0);
    expect(cart.items()).toEqual([]);
  });

  it('FR-08: quantities are whole numbers of books', () => {
    cart.add(EMMA);
    cart.updateQuantity(EMMA.isbn, 2.5);
    expect(Number.isInteger(cart.items()[0].quantity)).toBe(true);
  });

  it('FR-08: an invalid quantity leaves the cart unchanged', () => {
    cart.add(EMMA, 2);
    cart.updateQuantity(EMMA.isbn, NaN);
    expect(cart.items()[0].quantity).toBe(2);
  });

  it('FR-08: removes a book and keeps the others', () => {
    cart.add(DUNE);
    cart.add(EMMA);
    cart.remove(DUNE.isbn);
    expect(cart.items().map((i) => i.isbn)).toEqual([EMMA.isbn]);
  });

  it('counts every copy for the header badge', () => {
    cart.add(DUNE, 2);
    cart.add(EMMA, 3);
    expect(cart.count()).toBe(5);
  });

  it('works out the subtotal to the cent', () => {
    cart.add(DUNE, 3); // 56.97
    cart.add(EMMA, 1); // 9.50
    expect(cart.subtotal()).toBe(66.47);
  });

  it('clear() empties the cart', () => {
    cart.add(DUNE);
    cart.clear();
    expect(cart.items()).toEqual([]);
  });

  it('keeps the cart after a page refresh', () => {
    cart.add(DUNE, 2);
    const reloaded = newService();
    expect(reloaded.items()).toEqual([{ ...DUNE, quantity: 2 }]);
  });

  it('starts empty if the saved cart is damaged', () => {
    localStorage.setItem('bookworm_cart', '{not json');
    expect(newService().items()).toEqual([]);
  });
});
