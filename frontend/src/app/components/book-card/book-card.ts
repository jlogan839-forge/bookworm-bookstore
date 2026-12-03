import { CurrencyPipe, NgOptimizedImage } from '@angular/common';
import { ChangeDetectionStrategy, Component, input, output, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Book } from '../../api/book';
import { StarRating } from '../star-rating/star-rating';

/** One book in a grid: cover, title, author, genre, rating, description, price, stock, and add to cart (FR-11). */
@Component({
  selector: 'app-book-card',
  imports: [CurrencyPipe, NgOptimizedImage, RouterLink, StarRating],
  templateUrl: './book-card.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BookCard {
  readonly book = input.required<Book>();
  readonly addToCart = output<Book>();

  /** True if the cover image failed to load, so we show the placeholder instead. */
  protected readonly coverFailed = signal(false);
}
