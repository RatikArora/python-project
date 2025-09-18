import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { SessionRequest } from '../../services/session.service';

@Component({
  selector: 'app-session-request-card',
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatChipsModule,
    MatFormFieldModule,
    MatInputModule,
    ReactiveFormsModule
  ],
  templateUrl: './session-request-card.html',
  styleUrl: './session-request-card.scss'
})
export class SessionRequestCard {
  @Input() request!: SessionRequest;
  @Output() onResponse = new EventEmitter<{
    requestId: number;
    status: 'approved' | 'rejected';
    response?: string;
  }>();

  responseControl = new FormControl('');
  showResponseField = false;
  pendingAction: 'approved' | 'rejected' | null = null;

  getStatusColor(): string {
    switch (this.request.status.toLowerCase()) {
      case 'pending': return '#ff9500';
      case 'approved': return '#34a853';
      case 'rejected': return '#ea4335';
      default: return '#9aa0a6';
    }
  }

  getStatusIcon(): string {
    switch (this.request.status.toLowerCase()) {
      case 'pending': return 'schedule';
      case 'approved': return 'check_circle';
      case 'rejected': return 'cancel';
      default: return 'help';
    }
  }

  formatDate(dateString: string): string {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit'
    });
  }

  onApprove() {
    if (this.showResponseField && this.pendingAction !== 'approved') {
      this.showResponseField = false;
      this.responseControl.setValue('');
    }
    
    this.pendingAction = 'approved';
    this.showResponseField = true;
    this.responseControl.setValue('Welcome! Your request has been approved.');
  }

  onReject() {
    if (this.showResponseField && this.pendingAction !== 'rejected') {
      this.showResponseField = false;
      this.responseControl.setValue('');
    }
    
    this.pendingAction = 'rejected';
    this.showResponseField = true;
    this.responseControl.setValue('');
  }

  onConfirmResponse() {
    if (this.pendingAction) {
      this.onResponse.emit({
        requestId: this.request.id,
        status: this.pendingAction,
        response: this.responseControl.value || undefined
      });
      this.resetForm();
    }
  }

  onCancelResponse() {
    this.resetForm();
  }

  private resetForm() {
    this.showResponseField = false;
    this.pendingAction = null;
    this.responseControl.setValue('');
  }

  getFullImageUrl(imageUrl: string | null | undefined): string {
    if (!imageUrl) return '/assets/default-avatar.svg';
    
    if (imageUrl.startsWith('http://') || imageUrl.startsWith('https://')) {
      return imageUrl;
    }
    
    if (imageUrl.startsWith('/uploads')) {
      return `http://localhost:8000${imageUrl}`;
    }
    
    return `http://localhost:8000/uploads/${imageUrl}`;
  }

  isPending(): boolean {
    return this.request.status.toLowerCase() === 'pending';
  }
}