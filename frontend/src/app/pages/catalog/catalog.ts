import { ViewportScroller } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
  signal,
} from '@angular/core';
import { rxResource, takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { debounceTime, distinctUntilChanged, map } from 'rxjs';

import { Book, BookPage, BookSort } from '../../api/book';
import { BookCard } from '../../components/book-card/book-card';
import { BookService } from '../../services/book.service';
import { CartService } from '../../services/cart.service';

/** FR-14: the ways the catalog can be ordered, in the order the dropdown lists them. */
const SORT_OPTIONS: { value: BookSort; label: string }[] = [
  { value: 'title', label: 'Title (A–Z)' },
  { value: 'top_rated', label: 'Top rated' },
  { value: 'best_selling', label: 'Best sellers' },
];

/**
 * FR-01 (search), FR-02 (browse by genre), and FR-14 (top rated / best sellers),
 * one page at a time. Search, genre, sort, and page live in the URL
 * (?q=...&genre=...&sort=...&page=...) so results can be linked and the back button works.
 */
@Component({
  selector: 'app-catalog',
  imports: [BookCard, ReactiveFormsModule],
  templateUrl: './catalog.html',
  styleUrl: './catalog.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Catalog {
  private readonly bookService = inject(BookService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  cart = inject(CartService);
  private readonly scroller = inject(ViewportScroller);

  private readonly queryParams = toSignal(this.route.queryParamMap, { requireSync: true });
  protected readonly q = computed(() => this.queryParams().get('q')?.trim() ?? '');
  protected readonly genre = computed(() => this.queryParams().get('genre') ?? '');
  /** Sort order from the URL. Missing or unknown means by title. */
  protected readonly sort = computed<BookSort>(() => {
    const sort = this.queryParams().get('sort');
    return SORT_OPTIONS.find((o) => o.value === sort)?.value ?? 'title';
  });
  protected readonly sortOptions = SORT_OPTIONS;
  /** Page number from the URL. Missing or invalid means page 1. */
  protected readonly page = computed(() => {
    const page = Number(this.queryParams().get('page'));
    return Number.isInteger(page) && page >= 1 ? page : 1;
  });
  protected readonly hasFilters = computed(() => !!this.q() || !!this.genre());

  protected readonly searchControl = new FormControl(this.q(), { nonNullable: true });

  protected readonly books = rxResource({
    params: () => ({ q: this.q(), genre: this.genre(), sort: this.sort(), page: this.page() }),
    stream: ({ params }) => this.bookService.getBooks(params),
  });

  private readonly genres = rxResource({ stream: () => this.bookService.getGenres() });
  protected readonly genreOptions = computed(() =>
    this.genres.hasValue() ? this.genres.value() : [],
  );

  /** The loaded page of results, or null while loading or after an error. */
  private readonly result = computed<BookPage | null>(() =>
    this.books.hasValue() ? this.books.value() : null,
  );
  protected readonly visibleBooks = computed<Book[]>(() => this.result()?.items ?? []);
  protected readonly totalPages = computed(() => this.result()?.totalPages ?? 0);
  /** True when the URL asks for a page past the last one. */
  protected readonly pageOutOfRange = computed(() => {
    const result = this.result();
    return !!result && result.items.length === 0 && result.total > 0;
  });

  /** Announced to screen readers whenever the results change. */
  protected readonly resultsSummary = computed(() => {
    if (this.books.isLoading()) return 'Loading books…';
    const result = this.result();
    if (!result) return '';

    const { total, page, perPage, items } = result;
    let text = `${total.toLocaleString('en-US')} ${total === 1 ? 'book' : 'books'}`;
    if (this.q()) text += ` matching “${this.q()}”`;
    if (this.genre()) text += ` in ${this.genre()}`;
    if (this.sort() !== 'title') {
      text += `, ${this.sort() === 'top_rated' ? 'top rated' : 'best sellers'} first`;
    }
    if (result.totalPages > 1 && items.length) {
      const first = (page - 1) * perPage + 1;
      text = `Showing ${first}–${first + items.length - 1} of ${text}`;
    }
    return text;
  });

  /** Placeholder feedback until the cart is built. */
  protected readonly cartMessage = signal('');

  protected readonly skeletons = Array.from({ length: 8 }, (_, i) => i);

  constructor() {
    // Search as the user types, without adding a history entry per keystroke
    this.searchControl.valueChanges
      .pipe(
        debounceTime(300),
        map((value) => value.trim()),
        distinctUntilChanged(),
        takeUntilDestroyed(),
      )
      .subscribe((value) => this.setQuery({ q: value }, true));

    // Keep the search box in sync when the URL changes (back button, "Clear filters")
    effect(() => {
      const q = this.q();
      if (this.searchControl.value.trim() !== q) {
        this.searchControl.setValue(q, { emitEvent: false });
      }
    });
  }

  protected search(event: Event): void {
    event.preventDefault();
    this.setQuery({ q: this.searchControl.value.trim() });
  }

  protected selectGenre(event: Event): void {
    this.setQuery({ genre: (event.target as HTMLSelectElement).value });
  }

  protected selectSort(event: Event): void {
    this.setQuery({ sort: (event.target as HTMLSelectElement).value as BookSort });
  }

  /** Clears the search and genre. The sort order stays, since it isn't a filter. */
  protected clearFilters(): void {
    const sort = this.sort();
    this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { sort: sort === 'title' ? null : sort },
    });
  }

  /** Each page change is a history entry, so the back button returns to the previous page. */
  protected goToPage(page: number): void {
    if (page < 1 || page === this.page()) return;
    this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { page: page > 1 ? page : null },
      queryParamsHandling: 'merge',
    });
    this.scroller.scrollToPosition([0, 0]);
  }

  protected onAddToCart(book: Book): void {
    this.cart.add(book);
    this.cartMessage.set(`${book.title} is added to the cart.`);
  }

  /** Change the search, genre, or sort. Any change starts the results over at page 1. */
  private setQuery(
    changes: { q?: string; genre?: string; sort?: BookSort },
    replaceUrl = false,
  ): void {
    const current = { q: this.q(), genre: this.genre(), sort: this.sort() };
    const next = { ...current, ...changes };
    if (next.q === current.q && next.genre === current.genre && next.sort === current.sort) {
      return;
    }

    this.router.navigate([], {
      relativeTo: this.route,
      // Empty and default values are removed from the URL
      queryParams: {
        q: next.q || null,
        genre: next.genre || null,
        sort: next.sort === 'title' ? null : next.sort,
        page: null,
      },
      queryParamsHandling: 'merge',
      replaceUrl,
    });
  }
}
