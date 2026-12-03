import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { Book } from '../../api/book';
import { BookCard } from './book-card';

const BOOK: Book = {
  isbn: '9780441172719',
  title: 'Dune',
  author: 'Frank Herbert',
  genre: 'Science Fiction',
  publicationYear: 1965,
  price: 18.99,
  stockQty: 8,
  inStock: true,
  description: null,
  coverUrl: null,
  averageRating: 4.2,
  reviewCount: 13,
};

describe('BookCard', () => {
  let fixture: ComponentFixture<BookCard>;
  let el: HTMLElement;

  async function render(book: Book) {
    fixture.componentRef.setInput('book', book);
    await fixture.whenStable();
  }

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [BookCard],
      providers: [provideRouter([])],
    }).compileComponents();
    fixture = TestBed.createComponent(BookCard);
    el = fixture.nativeElement;
  });

  it('shows the title, author, price, and links to the detail page', async () => {
    await render(BOOK);
    const link = el.querySelector('h2 a')!;
    expect(link.textContent).toContain('Dune');
    expect(link.getAttribute('href')).toBe('/books/9780441172719');
    expect(el.textContent).toContain('Frank Herbert');
    expect(el.textContent).toContain('$18.99');
    expect(el.textContent).toContain('In stock');
  });

  it('disables add to cart when out of stock', async () => {
    await render({ ...BOOK, stockQty: 0, inStock: false });
    expect(el.textContent).toContain('Out of stock');
    expect(el.querySelector('button')!.disabled).toBe(true);
  });

  it('emits the book when add to cart is clicked', async () => {
    await render(BOOK);
    const emitted: Book[] = [];
    fixture.componentInstance.addToCart.subscribe((b) => emitted.push(b));
    el.querySelector('button')!.click();
    expect(emitted).toEqual([BOOK]);
  });

  it('shows the average rating and review count', async () => {
    await render(BOOK);
    expect(el.textContent).toContain('4.2 (13 reviews)');
  });

  it('says when a book has no reviews yet', async () => {
    await render({ ...BOOK, averageRating: null, reviewCount: 0 });
    expect(el.textContent).toContain('No reviews yet');
  });

  it('shows the description, genre, and the other catalog fields (FR-11)', async () => {
    await render({ ...BOOK, description: 'A desert planet and the spice that rules it.' });
    expect(el.textContent).toContain('Science Fiction');
    expect(el.textContent).toContain('A desert planet and the spice that rules it.');
  });

  it('leaves the description out when the book has none', async () => {
    await render(BOOK);
    expect(el.querySelector('[data-testid="book-description"]')).toBeNull();
  });

  it('shows a placeholder when there is no cover', async () => {
    await render(BOOK);
    expect(el.querySelector('img')).toBeNull();
  });

  it('shows the cover image when there is one', async () => {
    await render({ ...BOOK, coverUrl: 'https://example.com/dune.jpg' });
    expect(el.querySelector('img')!.getAttribute('alt')).toBe('Cover of Dune');
  });
});
