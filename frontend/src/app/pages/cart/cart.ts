import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { CurrencyPipe } from '@angular/common';
import { CartService } from '../../services/cart.service';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-cart',
  imports: [CurrencyPipe, RouterLink],
  templateUrl: './cart.html',
  styleUrl: './cart.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Cart {
  cart = inject(CartService);

  // ISBN of the row being edited, or null when no row is being edited
  editing = signal<string | null>(null);

  saveQuantity(isbn: string, event: Event) {
    const input = event.target as HTMLInputElement;
    // An empty box isn't a quantity, so keep the old one instead of removing the book (#19)
    if (input.value.trim() === '') {
      const current = this.cart.items().find((i) => i.isbn === isbn);
      if (current) input.value = String(current.quantity);
      return;
    }
    this.cart.updateQuantity(isbn, Number(input.value));
  }
}
