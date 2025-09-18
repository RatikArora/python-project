# 📚 Angular 20 Comprehensive Notes
## Based on Your MentorMingle Project Implementation

---

## 📑 **TABLE OF CONTENTS**
1. [Angular 20 Overview & Core Concepts](#angular-20-overview--core-concepts)
2. [Standalone Components Architecture](#standalone-components-architecture)
3. [Signals & Reactive State Management](#signals--reactive-state-management)
4. [Component Lifecycle Hooks](#component-lifecycle-hooks)
5. [Dependency Injection & Services](#dependency-injection--services)
6. [Routing & Navigation](#routing--navigation)
7. [Forms & Validation](#forms--validation)
8. [HTTP Client & API Integration](#http-client--api-integration)
9. [Angular Material Integration](#angular-material-integration)
10. [Guards & Authentication](#guards--authentication)
11. [Change Detection & Performance](#change-detection--performance)
12. [Testing in Angular](#testing-in-angular)
13. [Best Practices & Patterns](#best-practices--patterns)

---

## 🚀 **ANGULAR 20 OVERVIEW & CORE CONCEPTS**

### **What is Angular 20?**
Angular 20 is the latest version of Google's TypeScript-based web application framework. Key features include:

**Major Improvements:**
- **Zoneless Change Detection**: Better performance with signal-based reactivity
- **Standalone Components**: No more NgModules required
- **Enhanced Signals**: More reactive and performant state management
- **Improved Hydration**: Better SSR support
- **Material Design 3**: Updated Angular Material components

**Architecture Philosophy:**
```
Component-Based Architecture
├── Components (UI Logic)
├── Services (Business Logic)
├── Guards (Route Protection)
├── Interceptors (HTTP Middleware)
└── Pipes (Data Transformation)
```

---

## 🧩 **STANDALONE COMPONENTS ARCHITECTURE**

### **What are Standalone Components?**
Standalone components are self-contained components that don't require NgModules.

**Traditional vs Standalone:**
```typescript
// ❌ Traditional (with NgModule)
@NgModule({
  declarations: [DashboardComponent],
  imports: [CommonModule, MatCardModule],
  exports: [DashboardComponent]
})
export class DashboardModule {}

// ✅ Standalone Component
@Component({
  selector: 'app-dashboard',
  standalone: true,                    // 🔑 Makes it standalone
  imports: [                          // 🔑 Direct imports
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    Navbar,                           // Other standalone components
    StatCard
  ],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.scss'
})
export class Dashboard implements OnInit {
  // Component logic
}
```

**Your Implementation Example:**
```typescript
// From your admin-dashboard.ts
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
  // Your component logic with signals
  isLoading = signal(false);
  stats = signal<any>(null);
  users = signal<any[]>([]);
}
```

**Benefits of Standalone Components:**
- 🎯 **Simplified Architecture**: No NgModules needed
- 📦 **Better Tree Shaking**: Unused imports are eliminated
- 🚀 **Faster Loading**: Direct component importing
- 🔧 **Easier Testing**: Less boilerplate setup

---

## 📡 **SIGNALS & REACTIVE STATE MANAGEMENT**

### **What are Angular Signals?**
Signals are Angular's new reactive state management system that provides fine-grained reactivity.

**Signal Types:**

**1. Writable Signals:**
```typescript
// From your admin-dashboard.ts
export class AdminDashboard {
  // Simple signals
  isLoading = signal(false);           // boolean signal
  users = signal<User[]>([]);          // array signal
  error = signal<string | null>(null); // union type signal
  
  // Updating signals
  loadUsers() {
    this.isLoading.set(true);          // Set value
    this.users.update(current => [     // Update based on current
      ...current, 
      newUser
    ]);
  }
}
```

**2. Computed Signals:**
```typescript
export class Dashboard {
  users = signal<User[]>([]);
  
  // Automatically recalculates when users() changes
  activeUsers = computed(() => 
    this.users().filter(user => user.is_active)
  );
  
  userCount = computed(() => this.users().length);
  
  // Complex computations
  userStatistics = computed(() => ({
    total: this.users().length,
    active: this.activeUsers().length,
    coaches: this.users().filter(u => u.role === 'coach').length,
    coachees: this.users().filter(u => u.role === 'coachee').length
  }));
}
```

**3. Effects:**
```typescript
export class Dashboard {
  userCount = signal(0);
  
  constructor() {
    // Runs whenever userCount changes
    effect(() => {
      console.log('User count changed:', this.userCount());
      
      // Update document title
      if (this.userCount() > 0) {
        document.title = `Dashboard (${this.userCount()} users)`;
      }
    });
  }
}
```

**Signal Usage in Templates:**
```html
<!-- From your dashboard implementation -->
<div class="stats-grid">
  <!-- Call signals as functions -->
  <div>Total Users: {{ userCount() }}</div>
  <div>Active: {{ activeUsers().length }}</div>
  
  <!-- Use in structural directives -->
  @if (isLoading()) {
    <mat-progress-spinner></mat-progress-spinner>
  }
  
  @for (user of users(); track user.id) {
    <mat-card>{{ user.name }}</mat-card>
  }
  
  <!-- Event handlers -->
  <button (click)="isLoading.set(true)">
    Load Data
  </button>
</div>
```

**Benefits of Signals:**
- ⚡ **Better Performance**: Fine-grained updates
- 🎯 **Precise Reactivity**: Only affected components update
- 🔄 **Automatic Tracking**: Dependencies tracked automatically
- 🐛 **Easier Debugging**: Clear data flow

---

## 🔄 **COMPONENT LIFECYCLE HOOKS**

### **Lifecycle Hook Order:**
```
Constructor → OnInit → AfterViewInit → OnDestroy
```

**Your Implementation Examples:**

**1. OnInit - Component Initialization:**
```typescript
// From your dashboard.ts
export class Dashboard implements OnInit {
  ngOnInit() {
    // Initialize component state
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
      if (!user) {
        this.router.navigate(['/login']);
      } else {
        this.loadDashboardData();    // Load initial data
      }
    });
  }
  
  private loadDashboardData() {
    // Load dashboard-specific data
    this.sessionService.getSessionStats().subscribe(stats => {
      this.sessionStats = stats;
    });
    
    this.notificationService.getNotifications().subscribe(notifications => {
      this.recentNotifications = notifications;
    });
  }
}
```

**2. OnDestroy - Cleanup:**
```typescript
export class Dashboard implements OnInit, OnDestroy {
  private destroy$ = new Subject<void>();
  
  ngOnInit() {
    // Use takeUntil for automatic unsubscription
    this.authService.currentUser$.pipe(
      takeUntil(this.destroy$)
    ).subscribe(user => {
      // Handle user changes
    });
  }
  
  ngOnDestroy() {
    // Cleanup subscriptions
    this.destroy$.next();
    this.destroy$.complete();
    
    // Other cleanup
    if (this.intervalId) {
      clearInterval(this.intervalId);
    }
  }
}
```

**3. AfterViewInit - View Initialization:**
```typescript
export class Dashboard implements AfterViewInit {
  @ViewChild('chart') chartElement!: ElementRef;
  
  ngAfterViewInit() {
    // DOM is ready, initialize third-party libraries
    this.initializeChart();
  }
  
  private initializeChart() {
    // Chart.js or other DOM-dependent code
  }
}
```

**Memory Leak Prevention:**
```typescript
// Strategy 1: takeUntil Pattern (Recommended)
export class MyComponent implements OnInit, OnDestroy {
  private destroy$ = new Subject<void>();
  
  ngOnInit() {
    this.service.getData().pipe(
      takeUntil(this.destroy$)
    ).subscribe();
  }
  
  ngOnDestroy() {
    this.destroy$.next();
    this.destroy$.complete();
  }
}

// Strategy 2: Async Pipe (Best for templates)
@Component({
  template: `<div>{{ data$ | async }}</div>`
})
export class MyComponent {
  data$ = this.service.getData(); // No manual subscription needed
}
```

---

## 💉 **DEPENDENCY INJECTION & SERVICES**

### **Angular's DI System:**

**Service Creation:**
```typescript
// From your auth.service.ts
@Injectable({
  providedIn: 'root'  // 🔑 Singleton service
})
export class AuthService {
  private currentUserSubject = new BehaviorSubject<User | null>(null);
  public currentUser$ = this.currentUserSubject.asObservable();
  
  constructor(
    private http = inject(HttpClient),
    private router = inject(Router)
  ) {}
  
  login(credentials: LoginRequest): Observable<AuthResponse> {
    return this.http.post<AuthResponse>('/api/login', credentials);
  }
}
```

**Modern Injection with inject():**
```typescript
// From your components
export class Dashboard {
  // Modern functional injection (Angular 14+)
  private authService = inject(AuthService);
  private router = inject(Router);
  private dialog = inject(MatDialog);
  private snackBar = inject(MatSnackBar);
  
  // Traditional constructor injection
  constructor(
    private sessionService: SessionService,
    private userService: UserService
  ) {}
}
```

**Service Patterns in Your Project:**

**1. HTTP Service Pattern:**
```typescript
// From your session.service.ts
@Injectable({
  providedIn: 'root'
})
export class SessionService {
  private apiUrl = 'http://localhost:8000';
  private http = inject(HttpClient);
  private authService = inject(AuthService);
  
  getSessions(): Observable<Session[]> {
    const headers = this.authService.getAuthHeaders();
    return this.http.get<Session[]>(`${this.apiUrl}/sessions`, { headers });
  }
  
  createSession(sessionData: SessionCreate): Observable<Session> {
    const headers = this.authService.getAuthHeaders();
    return this.http.post<Session>(`${this.apiUrl}/sessions`, sessionData, { headers });
  }
}
```

**2. State Management Service:**
```typescript
// From your notification.service.ts
@Injectable({
  providedIn: 'root'
})
export class NotificationService {
  private notifications = signal<Notification[]>([]);
  private loading = signal(false);
  
  // Public readonly signals
  notifications$ = this.notifications.asReadonly();
  loading$ = this.loading.asReadonly();
  
  loadNotifications() {
    this.loading.set(true);
    this.http.get<Notification[]>('/api/notifications').subscribe({
      next: (notifications) => {
        this.notifications.set(notifications);
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }
}
```

---

## 🗺️ **ROUTING & NAVIGATION**

### **Standalone Component Routing:**

**Route Configuration:**
```typescript
// From your app.routes.ts
export const routes: Routes = [
  { path: '', redirectTo: '/dashboard', pathMatch: 'full' },
  {
    path: 'login',
    loadComponent: () => import('./components/login/login')
      .then(m => m.Login)
  },
  {
    path: 'dashboard',
    loadComponent: () => import('./components/dashboard/dashboard')
      .then(m => m.Dashboard),
    canActivate: [authGuard]
  },
  {
    path: 'admin',
    loadComponent: () => import('./components/admin-dashboard/admin-dashboard')
      .then(m => m.AdminDashboard),
    canActivate: [authGuard]
  },
  { path: '**', redirectTo: '/login' }
];
```

**App Configuration:**
```typescript
// From your app.config.ts
export const appConfig: ApplicationConfig = {
  providers: [
    provideZonelessChangeDetection(),    // 🔑 Zoneless change detection
    provideRouter(routes),               // 🔑 Router configuration
    provideHttpClient(withFetch()),      // 🔑 HTTP client with fetch API
    provideAnimationsAsync(),            // 🔑 Animations
    provideNativeDateAdapter(),          // 🔑 Date adapter
    provideClientHydration(withEventReplay()) // 🔑 SSR hydration
  ]
};
```

**Navigation in Components:**
```typescript
// From your dashboard.ts
export class Dashboard {
  private router = inject(Router);
  
  onViewCoaches() {
    this.router.navigate(['/find-coaches']);
  }
  
  onBrowseSessions() {
    this.router.navigate(['/sessions']);
  }
  
  navigateWithParams() {
    this.router.navigate(['/sessions'], {
      queryParams: { filter: 'active' },
      fragment: 'top'
    });
  }
}
```

### **Guards:**

**Functional Guards (Modern Approach):**
```typescript
// From your auth.guard.ts
export const authGuard = (): Observable<boolean> | boolean => {
  const authService = inject(AuthService);
  const router = inject(Router);

  if (!authService.isLoggedIn()) {
    router.navigate(['/login']);
    return false;
  }

  const currentUser = authService.getCurrentUser();
  if (currentUser) {
    return true;
  }

  return authService.getCurrentUserFromAPI().pipe(
    map(() => true),
    catchError(() => {
      authService.logout();
      router.navigate(['/login']);
      return of(false);
    })
  );
};
```

---

## 📝 **FORMS & VALIDATION**

### **Reactive Forms Implementation:**

**Form Setup:**
```typescript
// From your register.ts
export class Register {
  private fb = inject(FormBuilder);
  
  registerForm = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
    confirm_password: ['', Validators.required],
    first_name: ['', Validators.required],
    last_name: ['', Validators.required],
    role: ['coachee', Validators.required]
  }, {
    validators: [passwordMatchValidator] // Custom validator
  });
  
  // Form state signals
  isSubmitting = signal(false);
  
  onSubmit() {
    if (this.registerForm.valid) {
      this.isSubmitting.set(true);
      const userData = this.registerForm.value as RegisterRequest;
      
      this.authService.register(userData).subscribe({
        next: () => {
          this.router.navigate(['/login']);
          this.isSubmitting.set(false);
        },
        error: (error) => {
          this.handleError(error);
          this.isSubmitting.set(false);
        }
      });
    }
  }
}
```

**Custom Validators:**
```typescript
// Custom password match validator
function passwordMatchValidator(control: AbstractControl) {
  const password = control.get('password');
  const confirmPassword = control.get('confirm_password');
  
  if (password && confirmPassword && password.value !== confirmPassword.value) {
    return { passwordMatch: true };
  }
  
  return null;
}
```

**Template Form Implementation:**
```html
<!-- From your register.html -->
<form [formGroup]="registerForm" (ngSubmit)="onSubmit()">
  <mat-form-field appearance="outline">
    <mat-label>Email</mat-label>
    <input matInput type="email" formControlName="email" required>
    
    @if (registerForm.get('email')?.hasError('required')) {
      <mat-error>Email is required</mat-error>
    }
    @if (registerForm.get('email')?.hasError('email')) {
      <mat-error>Invalid email format</mat-error>
    }
  </mat-form-field>
  
  <mat-form-field appearance="outline">
    <mat-label>Password</mat-label>
    <input matInput type="password" formControlName="password" required>
    
    @if (registerForm.get('password')?.hasError('required')) {
      <mat-error>Password is required</mat-error>
    }
    @if (registerForm.get('password')?.hasError('minlength')) {
      <mat-error>Password must be at least 8 characters</mat-error>
    }
  </mat-form-field>
  
  <button mat-raised-button type="submit" 
          color="primary" 
          [disabled]="registerForm.invalid || isSubmitting()">
    @if (isSubmitting()) {
      <mat-spinner diameter="20"></mat-spinner>
    } @else {
      Register
    }
  </button>
</form>
```

---

## 🌐 **HTTP CLIENT & API INTEGRATION**

### **HTTP Service Pattern:**

**Service Implementation:**
```typescript
// HTTP client setup
@Injectable({
  providedIn: 'root'
})
export class UserService {
  private apiUrl = 'http://localhost:8000';
  private http = inject(HttpClient);
  private authService = inject(AuthService);
  
  // GET request with headers
  getCurrentUser(): Observable<User> {
    const headers = this.authService.getAuthHeaders();
    return this.http.get<User>(`${this.apiUrl}/users/me`, { headers });
  }
  
  // POST request
  updateProfile(profileData: UserProfile): Observable<User> {
    const headers = this.authService.getAuthHeaders();
    return this.http.put<User>(`${this.apiUrl}/users/me/profile`, profileData, { headers });
  }
  
  // File upload
  uploadProfileImage(file: File): Observable<any> {
    const formData = new FormData();
    formData.append('file', file);
    
    const headers = this.authService.getAuthHeaders();
    return this.http.post(`${this.apiUrl}/upload/profile-image`, formData, { headers });
  }
}
```

**Error Handling:**
```typescript
// Centralized error handling
@Injectable()
export class ErrorInterceptor implements HttpInterceptor {
  intercept(req: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    return next.handle(req).pipe(
      catchError((error: HttpErrorResponse) => {
        if (error.status === 401) {
          // Handle unauthorized
          this.authService.logout();
          this.router.navigate(['/login']);
        }
        
        return throwError(() => error);
      })
    );
  }
}
```

**Component HTTP Usage:**
```typescript
// From your dashboard.ts
export class Dashboard {
  private loadDashboardData() {
    // Multiple HTTP calls
    forkJoin({
      stats: this.sessionService.getSessionStats(),
      notifications: this.notificationService.getNotifications(),
      profile: this.userService.getCurrentUser()
    }).subscribe({
      next: ({ stats, notifications, profile }) => {
        this.sessionStats = stats;
        this.recentNotifications = notifications;
        this.userProfile = profile;
      },
      error: (error) => {
        console.error('Error loading dashboard data:', error);
      }
    });
  }
}
```

---

## 🎨 **ANGULAR MATERIAL INTEGRATION**

### **Material Components in Standalone Architecture:**

**Component Setup:**
```typescript
// From your dashboard.ts
@Component({
  selector: 'app-dashboard',
  imports: [
    // Core modules
    CommonModule,
    
    // Material modules
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatToolbarModule,
    MatSnackBarModule,
    MatDialogModule,
    MatTableModule,
    MatChipsModule,
    MatProgressSpinnerModule,
    MatTabsModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatCheckboxModule
  ],
  // ...
})
export class Dashboard {
  private dialog = inject(MatDialog);
  private snackBar = inject(MatSnackBar);
}
```

**Dialog Implementation:**
```typescript
// Opening dialogs
openCreateSessionModal() {
  const dialogRef = this.dialog.open(CreateSessionModal, {
    width: '600px',
    data: { user: this.currentUser },
    disableClose: false
  });

  dialogRef.afterClosed().subscribe(result => {
    if (result) {
      this.loadDashboardData();
      this.snackBar.open('Session created successfully!', 'Close', {
        duration: 3000
      });
    }
  });
}

// Dialog component
@Component({
  selector: 'app-create-session-modal',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatSelectModule
  ],
  // ...
})
export class CreateSessionModal {
  constructor(
    public dialogRef: MatDialogRef<CreateSessionModal>,
    @Inject(MAT_DIALOG_DATA) public data: any
  ) {}
  
  onSave() {
    if (this.sessionForm.valid) {
      this.dialogRef.close(this.sessionForm.value);
    }
  }
  
  onCancel() {
    this.dialogRef.close();
  }
}
```

**SnackBar Usage:**
```typescript
// Success messages
showSuccess(message: string) {
  this.snackBar.open(message, 'Close', {
    duration: 3000,
    panelClass: ['success-snackbar']
  });
}

// Error messages
showError(message: string) {
  this.snackBar.open(message, 'Close', {
    duration: 5000,
    panelClass: ['error-snackbar']
  });
}
```

**Table Implementation:**
```typescript
// From your admin-dashboard
export class AdminDashboard {
  userColumns: string[] = ['name', 'email', 'role', 'status', 'userActions'];
  users = signal<User[]>([]);
  
  suspendUser(userId: number) {
    this.http.put(`/api/admin/users/${userId}/suspend`, {}).subscribe({
      next: () => {
        this.snackBar.open('User suspended successfully', 'Close', {
          duration: 3000
        });
        this.loadUsers();
      }
    });
  }
}
```

```html
<!-- Material table template -->
<mat-table [dataSource]="users()" class="users-table">
  <ng-container matColumnDef="name">
    <mat-header-cell *matHeaderCellDef>Name</mat-header-cell>
    <mat-cell *matCellDef="let user">
      {{ user.first_name }} {{ user.last_name }}
    </mat-cell>
  </ng-container>
  
  <ng-container matColumnDef="email">
    <mat-header-cell *matHeaderCellDef>Email</mat-header-cell>
    <mat-cell *matCellDef="let user">{{ user.email }}</mat-cell>
  </ng-container>
  
  <ng-container matColumnDef="userActions">
    <mat-header-cell *matHeaderCellDef>Actions</mat-header-cell>
    <mat-cell *matCellDef="let user">
      <button mat-icon-button color="warn" (click)="suspendUser(user.id)">
        <mat-icon>block</mat-icon>
      </button>
    </mat-cell>
  </ng-container>
  
  <mat-header-row *matHeaderRowDef="userColumns"></mat-header-row>
  <mat-row *matRowDef="let row; columns: userColumns;"></mat-row>
</mat-table>
```

---

## ⚡ **CHANGE DETECTION & PERFORMANCE**

### **Zoneless Change Detection:**

**What's New in Angular 20:**
```typescript
// app.config.ts
export const appConfig: ApplicationConfig = {
  providers: [
    provideZonelessChangeDetection(), // 🔑 New zoneless CD
    // other providers
  ]
};
```

**OnPush Strategy:**
```typescript
@Component({
  selector: 'app-session-card',
  changeDetection: ChangeDetectionStrategy.OnPush,
  standalone: true
})
export class SessionCardComponent {
  @Input() session = input.required<Session>();
  @Output() sessionSelected = output<Session>();
  
  // Signals work perfectly with OnPush
  isLoading = signal(false);
  isSelected = signal(false);
}
```

**Performance Optimization Techniques:**

**1. TrackBy Functions:**
```typescript
// Efficient list rendering
@Component({
  template: `
    <div *ngFor="let session of sessions(); trackBy: trackBySessionId">
      <app-session-card [session]="session"></app-session-card>
    </div>
  `
})
export class SessionListComponent {
  sessions = signal<Session[]>([]);
  
  trackBySessionId(index: number, session: Session): number {
    return session.id; // Angular tracks by ID instead of object reference
  }
}
```

**2. Lazy Loading:**
```typescript
// Route-level lazy loading
const routes: Routes = [
  {
    path: 'admin',
    loadComponent: () => import('./admin-dashboard/admin-dashboard')
      .then(m => m.AdminDashboard)
  }
];
```

**3. Virtual Scrolling:**
```typescript
@Component({
  template: `
    <cdk-virtual-scroll-viewport itemSize="120" class="viewport">
      <div *cdkVirtualFor="let session of sessions; trackBy: trackByFn">
        <app-session-card [session]="session"></app-session-card>
      </div>
    </cdk-virtual-scroll-viewport>
  `
})
export class SessionListComponent {
  sessions = signal<Session[]>([]);
}
```

---

## 🧪 **TESTING IN ANGULAR**

### **Testing Standalone Components:**

**Component Testing:**
```typescript
// dashboard.component.spec.ts
describe('Dashboard Component', () => {
  let component: Dashboard;
  let fixture: ComponentFixture<Dashboard>;
  let authService: jasmine.SpyObj<AuthService>;

  beforeEach(async () => {
    const authServiceSpy = jasmine.createSpyObj('AuthService', 
      ['getCurrentUser', 'isLoggedIn']);

    await TestBed.configureTestingModule({
      imports: [
        Dashboard, // Import standalone component directly
        HttpClientTestingModule,
        NoopAnimationsModule
      ],
      providers: [
        { provide: AuthService, useValue: authServiceSpy }
      ]
    }).compileComponents();

    fixture = TestBed.createComponent(Dashboard);
    component = fixture.componentInstance;
    authService = TestBed.inject(AuthService) as jasmine.SpyObj<AuthService>;
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should load dashboard data on init', () => {
    authService.getCurrentUser.and.returnValue({ id: 1, name: 'Test User' });
    
    component.ngOnInit();
    
    expect(component.currentUser).toBeDefined();
  });
});
```

**Service Testing:**
```typescript
// auth.service.spec.ts
describe('AuthService', () => {
  let service: AuthService;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [AuthService]
    });
    
    service = TestBed.inject(AuthService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  it('should login user', () => {
    const mockResponse = {
      access_token: 'fake-token',
      user: { id: 1, email: 'test@example.com' }
    };

    service.login({ email: 'test@example.com', password: 'password' })
      .subscribe(response => {
        expect(response.access_token).toBe('fake-token');
      });

    const req = httpMock.expectOne('http://localhost:8000/login');
    expect(req.request.method).toBe('POST');
    req.flush(mockResponse);
  });
});
```

---

## 🎯 **BEST PRACTICES & PATTERNS**

### **1. Component Architecture:**
```typescript
// Smart vs Dumb components
// Smart Component (Container)
@Component({
  selector: 'app-dashboard',
  template: `
    <app-session-list 
      [sessions]="sessions()" 
      (sessionSelected)="onSessionSelected($event)">
    </app-session-list>
  `
})
export class Dashboard {
  sessions = signal<Session[]>([]);
  
  onSessionSelected(session: Session) {
    // Handle business logic
  }
}

// Dumb Component (Presentational)
@Component({
  selector: 'app-session-list',
  template: `
    <div *ngFor="let session of sessions()">
      <button (click)="sessionSelected.emit(session)">
        {{ session.title }}
      </button>
    </div>
  `
})
export class SessionListComponent {
  sessions = input.required<Session[]>();
  sessionSelected = output<Session>();
}
```

### **2. Error Handling:**
```typescript
// Global error handler
@Injectable()
export class GlobalErrorHandler implements ErrorHandler {
  handleError(error: any): void {
    console.error('Global error:', error);
    
    // Send to logging service
    this.loggingService.logError(error);
    
    // Show user-friendly message
    this.snackBar.open('Something went wrong. Please try again.', 'Close', {
      duration: 5000
    });
  }
}
```

### **3. Signal Patterns:**
```typescript
// Resource pattern for async data
export class UserService {
  private users = signal<User[]>([]);
  private loading = signal(false);
  private error = signal<string | null>(null);
  
  // Readonly signals for components
  readonly users$ = this.users.asReadonly();
  readonly loading$ = this.loading.asReadonly();
  readonly error$ = this.error.asReadonly();
  
  loadUsers() {
    this.loading.set(true);
    this.error.set(null);
    
    this.http.get<User[]>('/api/users').subscribe({
      next: (users) => {
        this.users.set(users);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(err.message);
        this.loading.set(false);
      }
    });
  }
}
```

### **4. Memory Management:**
```typescript
// Subscription management
export class MyComponent implements OnInit, OnDestroy {
  private destroy$ = new Subject<void>();

  ngOnInit() {
    // All subscriptions automatically unsubscribed
    this.service.data$.pipe(
      takeUntil(this.destroy$)
    ).subscribe();
  }

  ngOnDestroy() {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
```

---

## 📋 **SUMMARY OF YOUR PROJECT USAGE**

**Features You've Implemented:**

✅ **Standalone Components** - All components are standalone
✅ **Signals** - Used for reactive state management  
✅ **Angular Material** - Comprehensive UI component library
✅ **Reactive Forms** - Login, register, profile forms
✅ **HTTP Client** - API integration with backend
✅ **Routing** - Lazy loaded routes with guards
✅ **Guards** - Authentication protection
✅ **Services** - Business logic separation
✅ **Dependency Injection** - Modern inject() function
✅ **Change Detection** - OnPush strategy optimization
✅ **Testing** - Component and service testing

**Your Architecture Pattern:**
```
MentorMingle Frontend
├── Components (Standalone)
│   ├── Dashboard (Admin/User)
│   ├── Authentication (Login/Register)
│   ├── Profile Management
│   └── Session Management
├── Services
│   ├── AuthService (Authentication)
│   ├── UserService (User management)
│   ├── SessionService (Session operations)
│   └── NotificationService (Notifications)
├── Guards
│   └── AuthGuard (Route protection)
└── Shared
    ├── Components (StatCard, Navbar)
    └── Modals (Session creation/editing)
```

This comprehensive implementation showcases modern Angular 20 patterns and best practices! 🚀