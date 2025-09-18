import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { MatChipsModule } from '@angular/material/chips';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSnackBarModule, MatSnackBar } from '@angular/material/snack-bar';
import { MatTabsModule } from '@angular/material/tabs';
import { MatSelectModule } from '@angular/material/select';
import { MatFormFieldModule } from '@angular/material/form-field';
import { Router } from '@angular/router';
import { HttpClient } from '@angular/common/http';

import { AuthService } from '../../services/auth';

@Component({
  selector: 'app-admin-dashboard',
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatTableModule,
    MatChipsModule,
    MatProgressSpinnerModule,
    MatSnackBarModule,
    MatTabsModule,
    MatSelectModule,
    MatFormFieldModule
  ],
  templateUrl: './admin-dashboard.html',
  styleUrl: './admin-dashboard.scss'
})
export class AdminDashboard implements OnInit {
  private authService = inject(AuthService);
  private router = inject(Router);
  private snackBar = inject(MatSnackBar);
  private http = inject(HttpClient);

  private apiUrl = 'http://localhost:8000';

  // Signals
  isLoading = signal(false);
  stats = signal<any>(null);
  users = signal<any[]>([]);
  sessions = signal<any[]>([]);
  error = signal<string | null>(null);

  userColumns: string[] = ['name', 'email', 'role', 'status', 'userActions'];
  sessionColumns: string[] = ['title', 'coach', 'sessionStatus', 'participants', 'price', 'sessionActions'];

  ngOnInit() {
    this.loadData();
  }

  loadData() {
    this.isLoading.set(true);
    this.error.set(null);

    const headers = this.authService.getAuthHeaders();

    // Load stats, users, and sessions in parallel
    Promise.all([
      this.http.get(`${this.apiUrl}/users/admin/stats`, { headers }).toPromise(),
      this.http.get(`${this.apiUrl}/users/admin/users`, { headers }).toPromise(),
      this.http.get(`${this.apiUrl}/users/admin/sessions`, { headers }).toPromise()
    ]).then(([statsData, usersData, sessionsData]) => {
      this.stats.set(statsData);
      this.users.set(usersData as any[]);
      this.sessions.set(sessionsData as any[]);
      this.isLoading.set(false);
    }).catch(error => {
      console.error('Failed to load admin data:', error);
      this.error.set('Failed to load admin data');
      this.isLoading.set(false);
      
      if (error.status === 403) {
        this.snackBar.open('Access denied. Admin privileges required.', 'Close', { duration: 5000 });
        this.router.navigate(['/dashboard']);
      }
    });
  }

  toggleUserStatus(user: any) {
    if (confirm(`Are you sure you want to ${user.is_active ? 'deactivate' : 'activate'} ${user.first_name} ${user.last_name}?`)) {
      const headers = this.authService.getAuthHeaders();
      
      this.http.put(`${this.apiUrl}/users/admin/users/${user.id}/toggle`, {}, { headers })
        .subscribe({
          next: (response: any) => {
            // Update user in the list
            const updatedUsers = this.users().map(u => 
              u.id === user.id ? { ...u, is_active: response.is_active } : u
            );
            this.users.set(updatedUsers);
            
            this.snackBar.open(response.message, 'Close', { duration: 3000 });
          },
          error: (error) => {
            console.error('Failed to toggle user status:', error);
            this.snackBar.open('Failed to update user status', 'Close', { duration: 5000 });
          }
        });
    }
  }

  getRoleColor(role: string): string {
    switch (role) {
      case 'admin': return 'accent';
      case 'coach': return 'primary';
      case 'coachee': return 'warn';
      default: return 'primary';
    }
  }

  getSessionStatusColor(status: string): string {
    switch (status) {
      case 'published': return 'primary';
      case 'completed': return 'accent';
      case 'cancelled': return 'warn';
      case 'full': return 'primary';
      case 'draft': return '';
      default: return '';
    }
  }

  updateSessionStatus(session: any, newStatus: string) {
    if (confirm(`Are you sure you want to change session "${session.title}" status to "${newStatus}"?`)) {
      const headers = this.authService.getAuthHeaders();
      
      this.http.put(`${this.apiUrl}/users/admin/sessions/${session.id}/status`, 
        { status: newStatus },
        { headers }
      ).subscribe({
        next: (response: any) => {
          // Update session in the list
          const updatedSessions = this.sessions().map(s => 
            s.id === session.id ? { ...s, status: newStatus } : s
          );
          this.sessions.set(updatedSessions);
          
          this.snackBar.open(response.message, 'Close', { duration: 3000 });
        },
        error: (error) => {
          console.error('Failed to update session status:', error);
          this.snackBar.open('Failed to update session status', 'Close', { duration: 5000 });
        }
      });
    }
  }
}