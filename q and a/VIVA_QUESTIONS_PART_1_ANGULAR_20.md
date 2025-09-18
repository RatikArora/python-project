# 🎯 MentorMingle - Comprehensive Viva Questions & Answers
## Part 1: Angular 20 Features, Architecture & Implementation

---

## 📖 **INDEX**
1. [Angular 20 Core Features](#angular-20-core-features)
2. [Standalone Components](#standalone-components)
3. [Signals & State Management](#signals--state-management)
4. [Angular Material Integration](#angular-material-integration)
5. [Routing & Navigation](#routing--navigation)
6. [HTTP Client & Services](#http-client--services)
7. [Forms & Validation](#forms--validation)
8. [Guards & Authentication](#guards--authentication)
9. [Component Lifecycle](#component-lifecycle)
10. [Change Detection](#change-detection)

---

## 🚀 **ANGULAR 20 CORE FEATURES**

### **Q1: What are the key new features introduced in Angular 20?**
**A:** Angular 20 introduces several groundbreaking features:
- **Standalone Components**: Components that don't require NgModules
- **Signals**: New reactive state management system
- **Zoneless Change Detection**: Opt-in experimental feature
- **Enhanced Control Flow**: @if, @for, @switch structural directives
- **SSR Improvements**: Better hydration and performance
- **Material Design 3**: Updated Angular Material components
- **Improved Bundle Analyzer**: Better tree-shaking
- **Standalone APIs**: Bootstrapping without NgModules

### **Q2: How does Angular 20 differ from previous versions architecturally?**
**A:** Key architectural differences:
```typescript
// Angular 19 and below
@NgModule({
  declarations: [AppComponent],
  imports: [BrowserModule, RouterModule],
  providers: [],
  bootstrap: [AppComponent]
})
export class AppModule { }

// Angular 20 - Standalone approach
export const appConfig: ApplicationConfig = {
  providers: [
    provideZonelessChangeDetection(),
    provideRouter(routes),
    provideHttpClient(withFetch())
  ]
};

bootstrapApplication(App, appConfig);
```

### **Q3: What is Zoneless Change Detection and why is it important?**
**A:** Zoneless Change Detection:
- **Traditional**: Uses Zone.js to monkey-patch async operations
- **Zoneless**: Manual control over change detection using Signals
- **Benefits**: Better performance, smaller bundle size, more predictable
- **Implementation**: 
```typescript
export const appConfig: ApplicationConfig = {
  providers: [
    provideZonelessChangeDetection(), // Enable zoneless
    // other providers
  ]
};
```

### **Q4: How does the new bootstrapping process work in Angular 20?**
**A:** New bootstrapping eliminates NgModules:
```typescript
// main.ts
import { bootstrapApplication } from '@angular/platform-browser';
import { App } from './app/app';
import { appConfig } from './app/app.config';

bootstrapApplication(App, appConfig)
  .catch(err => console.error(err));

// app.config.ts
export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideZonelessChangeDetection(),
    provideRouter(routes),
    provideHttpClient(withFetch()),
    provideAnimationsAsync(),
    provideNativeDateAdapter(),
    provideClientHydration(withEventReplay())
  ]
};
```

---

## 🧩 **STANDALONE COMPONENTS**

### **Q5: What are Standalone Components and how do they work?**
**A:** Standalone Components are self-contained components that don't require NgModules:
```typescript
@Component({
  selector: 'app-dashboard',
  standalone: true, // Makes it standalone
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    Navbar,
    StatCard
  ],
  templateUrl: 'dashboard.html',
  styleUrl: 'dashboard.scss'
})
export class Dashboard implements OnInit {
  // Component logic
}
```

### **Q6: How do imports work in Standalone Components?**
**A:** Imports directly specify dependencies:
```typescript
@Component({
  selector: 'app-login',
  imports: [
    CommonModule,           // Angular common directives
    ReactiveFormsModule,    // Reactive forms
    RouterModule,           // Router directives
    MatCardModule,          // Material components
    MatInputModule,
    MatButtonModule,
    // Custom components
    MyCustomComponent
  ],
  // ...
})
```

### **Q7: What are the benefits of Standalone Components?**
**A:** Key benefits:
- **Simplified Architecture**: No need for NgModules
- **Better Tree Shaking**: Only imported dependencies are bundled
- **Easier Testing**: Self-contained, easier to mock
- **Reduced Boilerplate**: Less configuration needed
- **Lazy Loading**: Direct component lazy loading
- **Micro-frontends**: Better support for modular architecture

### **Q8: How does lazy loading work with Standalone Components?**
**A:** Direct component lazy loading:
```typescript
// app.routes.ts
export const routes: Routes = [
  {
    path: 'dashboard',
    loadComponent: () => import('./components/dashboard/dashboard')
      .then(m => m.Dashboard),
    canActivate: [authGuard]
  },
  {
    path: 'profile',
    loadComponent: () => import('./components/profile/profile')
      .then(m => m.Profile),
    canActivate: [authGuard]
  }
];
```

---

## 📡 **SIGNALS & STATE MANAGEMENT**

### **Q9: What are Angular Signals and how do they work?**
**A:** Signals are Angular's new reactive state management system:
```typescript
import { signal, computed, effect } from '@angular/core';

@Component({
  // ...
})
export class AdminDashboard {
  // Writable signals
  isLoading = signal(false);
  users = signal<User[]>([]);
  selectedUser = signal<User | null>(null);
  
  // Computed signals
  activeUsers = computed(() => 
    this.users().filter(user => user.is_active)
  );
  
  userCount = computed(() => this.users().length);
  
  constructor() {
    // Effects run when signal values change
    effect(() => {
      console.log('User count changed:', this.userCount());
    });
  }
}
```

### **Q10: How do Signals compare to traditional change detection?**
**A:** Comparison:

| **Traditional (Zone.js)** | **Signals** |
|---------------------------|-------------|
| Global change detection | Targeted updates |
| Monkey-patches async ops | Manual control |
| Triggers full tree scan | Updates only affected components |
| Performance overhead | Optimized performance |
| Harder to debug | Predictable updates |

### **Q11: What are the different types of Signals?**
**A:** Three types of Signals:
```typescript
// 1. Writable Signal
const count = signal(0);
count.set(5);          // Set value
count.update(n => n + 1); // Update based on current

// 2. Computed Signal (read-only)
const doubleCount = computed(() => count() * 2);

// 3. Effects (side effects)
effect(() => {
  console.log('Count is:', count());
});
```

### **Q12: How do you use Signals in templates?**
**A:** Template usage:
```html
<!-- Call signal as function -->
<div>Loading: {{ isLoading() }}</div>
<div>User count: {{ userCount() }}</div>

<!-- Use in structural directives -->
@if (isLoading()) {
  <mat-spinner></mat-spinner>
}

@for (user of users(); track user.id) {
  <div>{{ user.name }}</div>
}

<!-- Event handlers -->
<button (click)="isLoading.set(true)">
  Start Loading
</button>
```

### **Q13: How do Signals work with HTTP requests?**
**A:** Signal-based HTTP handling:
```typescript
@Injectable({
  providedIn: 'root'
})
export class UserService {
  users = signal<User[]>([]);
  loading = signal(false);
  error = signal<string | null>(null);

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

---

## 🎨 **ANGULAR MATERIAL INTEGRATION**

### **Q14: How is Angular Material integrated in your project?**
**A:** Material integration in standalone components:
```typescript
@Component({
  selector: 'app-dashboard',
  imports: [
    // Material modules imported directly
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatToolbarModule,
    MatSnackBarModule,
    MatDialogModule,
    MatTableModule,
    MatChipsModule
  ],
  // ...
})
export class Dashboard {
  constructor(
    private dialog = inject(MatDialog),
    private snackBar = inject(MatSnackBar)
  ) {}
}
```

### **Q15: How do you handle Material theming in Angular 20?**
**A:** Material theming configuration:
```scss
// styles.scss
@use '@angular/material' as mat;

// Define palettes
$primary-palette: mat.define-palette(mat.$indigo-palette);
$accent-palette: mat.define-palette(mat.$pink-palette);
$warn-palette: mat.define-palette(mat.$red-palette);

// Create theme
$theme: mat.define-light-theme((
  color: (
    primary: $primary-palette,
    accent: $accent-palette,
    warn: $warn-palette,
  )
));

// Apply theme
@include mat.all-component-themes($theme);
```

### **Q16: How do you use Material Dialogs in standalone components?**
**A:** Dialog implementation:
```typescript
// Component
openCreateSessionModal() {
  const dialogRef = this.dialog.open(CreateSessionModal, {
    width: '600px',
    data: { user: this.currentUser }
  });

  dialogRef.afterClosed().subscribe(result => {
    if (result) {
      this.loadDashboardData();
    }
  });
}

// Dialog Component
@Component({
  selector: 'app-create-session-modal',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule
  ],
  // ...
})
export class CreateSessionModal {
  constructor(
    public dialogRef: MatDialogRef<CreateSessionModal>,
    @Inject(MAT_DIALOG_DATA) public data: any,
    private fb: FormBuilder
  ) {}
}
```

---

## 🗺️ **ROUTING & NAVIGATION**

### **Q17: How does routing work in Angular 20 with standalone components?**
**A:** Routing configuration:
```typescript
// app.routes.ts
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

// app.config.ts
export const appConfig: ApplicationConfig = {
  providers: [
    provideRouter(routes),
    // other providers
  ]
};
```

### **Q18: How do you implement navigation in components?**
**A:** Navigation implementation:
```typescript
@Component({
  // ...
})
export class Navbar {
  private router = inject(Router);

  navigateTo(route: string): void {
    this.router.navigate([route]);
  }

  isActiveRoute(route: string): boolean {
    return this.router.url === route || 
           this.router.url.startsWith(route + '/');
  }

  logout() {
    this.authService.logout();
    this.router.navigate(['/login']);
  }
}
```

### **Q19: What are functional guards and how do you use them?**
**A:** Functional guards in Angular 20:
```typescript
// auth.guard.ts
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

## 🌐 **HTTP CLIENT & SERVICES**

### **Q20: How is HTTP client configured in Angular 20?**
**A:** HTTP client setup:
```typescript
// app.config.ts
export const appConfig: ApplicationConfig = {
  providers: [
    provideHttpClient(withFetch()), // Use fetch API
    // other providers
  ]
};

// Service implementation
@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private http = inject(HttpClient);
  private apiUrl = 'http://localhost:8000';

  login(credentials: LoginRequest): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.apiUrl}/login`, credentials);
  }
}
```

### **Q21: How do you handle HTTP interceptors in Angular 20?**
**A:** Functional interceptors:
```typescript
// auth.interceptor.ts
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const authService = inject(AuthService);
  const token = authService.getToken();

  if (token) {
    const authReq = req.clone({
      headers: req.headers.set('Authorization', `Bearer ${token}`)
    });
    return next(authReq);
  }

  return next(req);
};

// app.config.ts
export const appConfig: ApplicationConfig = {
  providers: [
    provideHttpClient(
      withFetch(),
      withInterceptors([authInterceptor])
    ),
  ]
};
```

### **Q22: How do you handle error handling in HTTP services?**
**A:** Error handling patterns:
```typescript
@Injectable({
  providedIn: 'root'
})
export class SessionService {
  private handleError<T>(operation = 'operation', result?: T) {
    return (error: any): Observable<T> => {
      console.error(`${operation} failed:`, error);
      
      // Transform error for user
      let errorMessage = 'An unexpected error occurred';
      if (error.error?.detail) {
        errorMessage = error.error.detail;
      } else if (error.message) {
        errorMessage = error.message;
      }

      // Show user-friendly message
      this.snackBar.open(errorMessage, 'Close', {
        duration: 5000,
        panelClass: ['error-snackbar']
      });

      return of(result as T);
    };
  }

  createSession(sessionData: CreateSessionRequest): Observable<Session> {
    return this.http.post<Session>(`${this.apiUrl}/sessions/`, sessionData)
      .pipe(
        catchError(this.handleError<Session>('createSession'))
      );
  }
}
```

---

## 📝 **FORMS & VALIDATION**

### **Q23: How do you implement reactive forms in Angular 20?**
**A:** Reactive forms implementation:
```typescript
@Component({
  selector: 'app-register',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatSelectModule
  ],
  // ...
})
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

  onSubmit() {
    if (this.registerForm.valid) {
      const userData = this.registerForm.value as RegisterRequest;
      this.authService.register(userData).subscribe({
        next: () => this.router.navigate(['/login']),
        error: (error) => this.handleError(error)
      });
    }
  }
}
```

### **Q24: How do you create custom validators?**
**A:** Custom validator implementation:
```typescript
// Custom validator function
export function passwordMatchValidator(control: AbstractControl) {
  const password = control.get('password');
  const confirmPassword = control.get('confirm_password');

  if (!password || !confirmPassword) {
    return null;
  }

  return password.value === confirmPassword.value 
    ? null 
    : { passwordMismatch: true };
}

// Usage in component
registerForm = this.fb.group({
  // ... other controls
  password: ['', [Validators.required, Validators.minLength(8)]],
  confirm_password: ['', Validators.required]
}, {
  validators: [passwordMatchValidator]
});

// Template usage
@if (registerForm.get('confirm_password')?.hasError('passwordMismatch')) {
  <mat-error>Passwords do not match</mat-error>
}
```

### **Q25: How do you handle form state and validation in templates?**
**A:** Template form handling:
```html
<form [formGroup]="registerForm" (ngSubmit)="onSubmit()">
  <mat-form-field>
    <mat-label>Email</mat-label>
    <input matInput type="email" formControlName="email" required>
    
    @if (registerForm.get('email')?.hasError('required')) {
      <mat-error>Email is required</mat-error>
    }
    @if (registerForm.get('email')?.hasError('email')) {
      <mat-error>Invalid email format</mat-error>
    }
  </mat-form-field>

  <mat-form-field>
    <mat-label>Password</mat-label>
    <input matInput type="password" formControlName="password" required>
    
    @if (registerForm.get('password')?.hasError('required')) {
      <mat-error>Password is required</mat-error>
    }
    @if (registerForm.get('password')?.hasError('minlength')) {
      <mat-error>Password must be at least 8 characters</mat-error>
    }
  </mat-form-field>

  <button mat-raised-button 
          type="submit" 
          color="primary"
          [disabled]="registerForm.invalid || isLoading()">
    @if (isLoading()) {
      <mat-spinner diameter="20"></mat-spinner>
    } @else {
      Register
    }
  </button>
</form>
```

---

## 🔐 **GUARDS & AUTHENTICATION**

### **Q26: How does authentication work in your Angular 20 application?**
**A:** Authentication system:
```typescript
@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private currentUserSubject = new BehaviorSubject<User | null>(null);
  public currentUser$ = this.currentUserSubject.asObservable();

  constructor(
    private http = inject(HttpClient),
    @Inject(PLATFORM_ID) platformId: Object
  ) {
    this.isBrowser = isPlatformBrowser(platformId);
    
    if (this.isBrowser) {
      const token = this.getToken();
      if (token) {
        this.loadCurrentUser();
      }
    }
  }

  login(credentials: LoginRequest): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.apiUrl}/login`, credentials)
      .pipe(
        tap(response => {
          if (response.access_token && this.isBrowser) {
            localStorage.setItem('access_token', response.access_token);
            this.currentUserSubject.next(response.user);
          }
        })
      );
  }

  logout(): void {
    if (this.isBrowser) {
      localStorage.removeItem('access_token');
    }
    this.currentUserSubject.next(null);
  }

  getAuthHeaders(): HttpHeaders {
    const token = this.getToken();
    return new HttpHeaders({
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    });
  }
}
```

### **Q27: How do you implement role-based access control?**
**A:** Role-based guards:
```typescript
// Role-specific guards
export const adminGuard = (): Observable<boolean> | boolean => {
  const authService = inject(AuthService);
  const router = inject(Router);

  const currentUser = authService.getCurrentUser();
  
  if (!currentUser) {
    router.navigate(['/login']);
    return false;
  }

  if (currentUser.role !== 'admin') {
    router.navigate(['/dashboard']);
    return false;
  }

  return true;
};

export const coachGuard = (): Observable<boolean> | boolean => {
  const authService = inject(AuthService);
  const currentUser = authService.getCurrentUser();
  
  return currentUser?.role === 'coach' || currentUser?.role === 'admin';
};

// Usage in routes
{
  path: 'admin',
  loadComponent: () => import('./components/admin-dashboard/admin-dashboard')
    .then(m => m.AdminDashboard),
  canActivate: [authGuard, adminGuard]
}
```

---

## 🔄 **COMPONENT LIFECYCLE**

### **Q28: What are the Angular component lifecycle hooks and how do you use them?**
**A:** Lifecycle hooks in Angular 20:
```typescript
@Component({
  // ...
})
export class Dashboard implements OnInit, OnDestroy, AfterViewInit {
  private destroy$ = new Subject<void>();

  ngOnInit() {
    // Component initialization
    this.authService.currentUser$.pipe(
      takeUntil(this.destroy$)
    ).subscribe(user => {
      this.currentUser = user;
      if (!user) {
        this.router.navigate(['/login']);
      } else {
        this.loadDashboardData();
      }
    });
  }

  ngAfterViewInit() {
    // View initialization complete
    this.initializeCharts();
  }

  ngOnDestroy() {
    // Cleanup
    this.destroy$.next();
    this.destroy$.complete();
  }
}
```

### **Q29: How do you handle memory leaks and subscriptions?**
**A:** Memory management strategies:
```typescript
// Strategy 1: takeUntil pattern
export class MyComponent implements OnInit, OnDestroy {
  private destroy$ = new Subject<void>();

  ngOnInit() {
    this.dataService.getData().pipe(
      takeUntil(this.destroy$)
    ).subscribe(data => {
      // Handle data
    });
  }

  ngOnDestroy() {
    this.destroy$.next();
    this.destroy$.complete();
  }
}

// Strategy 2: Async pipe in template
@Component({
  template: `
    <div>{{ data$ | async }}</div>
  `
})
export class MyComponent {
  data$ = this.dataService.getData();
}

// Strategy 3: takeUntilDestroyed (Angular 16+)
export class MyComponent implements OnInit {
  private destroyRef = inject(DestroyRef);

  ngOnInit() {
    this.dataService.getData().pipe(
      takeUntilDestroyed(this.destroyRef)
    ).subscribe(data => {
      // Handle data
    });
  }
}
```

---

## ⚡ **CHANGE DETECTION**

### **Q30: How does change detection work in Angular 20?**
**A:** Change detection mechanisms:

**Traditional Zone.js:**
```typescript
// Automatic change detection triggers
- DOM events (click, keyup, etc.)
- HTTP requests
- Timers (setTimeout, setInterval)
- Promises and Observables
```

**Zoneless with Signals:**
```typescript
@Component({
  // ...
})
export class MyComponent {
  // Signal-based state
  count = signal(0);
  
  // Computed values update automatically
  doubleCount = computed(() => this.count() * 2);
  
  // Manual change detection when needed
  constructor(private cdr: ChangeDetectorRef) {}
  
  updateCount() {
    this.count.update(n => n + 1); // Triggers targeted updates
  }
  
  manualUpdate() {
    // Force change detection when needed
    this.cdr.detectChanges();
  }
}
```

**Performance Optimization:**
```typescript
@Component({
  changeDetection: ChangeDetectionStrategy.OnPush,
  // ...
})
export class OptimizedComponent {
  // OnPush only checks when:
  // 1. Input properties change
  // 2. Event is triggered
  // 3. Manual detectChanges() call
}
```

---

## 📊 **TESTING IN ANGULAR 20**

### **Q31: How do you test standalone components?**
**A:** Testing standalone components:
```typescript
describe('Dashboard Component', () => {
  let component: Dashboard;
  let fixture: ComponentFixture<Dashboard>;
  let authService: jasmine.SpyObj<AuthService>;

  beforeEach(async () => {
    const authServiceSpy = jasmine.createSpyObj('AuthService', 
      ['getCurrentUser', 'currentUser$']);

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
    const mockUser = { id: 1, name: 'Test User', role: 'coach' };
    authService.getCurrentUser.and.returnValue(mockUser);
    authService.currentUser$ = of(mockUser);

    component.ngOnInit();

    expect(component.currentUser).toEqual(mockUser);
  });
});
```

---

## 🎨 **ADVANCED ANGULAR 20 FEATURES**

### **Q32: How do you implement Server-Side Rendering (SSR) in Angular 20?**
**A:** SSR implementation:
```typescript
// app.config.server.ts
export const config = mergeApplicationConfig(appConfig, {
  providers: [
    provideServerRendering(),
    provideServerRouting()
  ]
});

// Component with SSR considerations
@Component({
  // ...
})
export class MyComponent implements OnInit {
  constructor(@Inject(PLATFORM_ID) private platformId: Object) {}

  ngOnInit() {
    if (isPlatformBrowser(this.platformId)) {
      // Browser-only code
      this.initializeBrowserFeatures();
    }
  }
}
```

### **Q33: How do you implement micro-frontends with Angular 20?**
**A:** Micro-frontend architecture:
```typescript
// Shell application
const routes: Routes = [
  {
    path: 'dashboard',
    loadChildren: () => import('dashboard-mf/Module')
      .then(m => m.DashboardModule)
  },
  {
    path: 'profile',
    loadComponent: () => import('profile-mf/Component')
      .then(m => m.ProfileComponent)
  }
];

// Shared services between micro-frontends
@Injectable({
  providedIn: 'root'
})
export class SharedStateService {
  private state = signal({});
  
  getState() {
    return this.state.asReadonly();
  }
  
  updateState(updates: any) {
    this.state.update(current => ({ ...current, ...updates }));
  }
}
```

---

## 📈 **PERFORMANCE OPTIMIZATION**

### **Q34: What performance optimization techniques do you use in Angular 20?**
**A:** Performance strategies:

**1. OnPush Change Detection:**
```typescript
@Component({
  changeDetection: ChangeDetectionStrategy.OnPush,
  // ...
})
export class OptimizedComponent {
  // Component only checks for changes when:
  // - Input properties change
  // - Events are triggered  
  // - Observables emit (with async pipe)
}
```

**2. TrackBy Functions:**
```typescript
// Component
trackByUserId(index: number, user: User): number {
  return user.id;
}

// Template
@for (user of users(); track trackByUserId($index, user)) {
  <div>{{ user.name }}</div>
}
```

**3. Lazy Loading:**
```typescript
const routes: Routes = [
  {
    path: 'feature',
    loadComponent: () => import('./feature/feature.component')
      .then(m => m.FeatureComponent)
  }
];
```

**4. Signal-based State:**
```typescript
// Reactive state updates only affected components
count = signal(0);
derivedValue = computed(() => this.count() * 2);
```

### **Q35: How do you measure and analyze performance in Angular 20?**
**A:** Performance analysis tools:
```typescript
// 1. Angular DevTools
// Browser extension for debugging

// 2. Webpack Bundle Analyzer
npm run build -- --analyze

// 3. Core Web Vitals
import { getCLS, getFID, getFCP, getLCP, getTTFB } from 'web-vitals';

getCLS(console.log);
getFID(console.log);
getFCP(console.log);
getLCP(console.log);
getTTFB(console.log);

// 4. Performance API
performance.mark('component-start');
// ... component logic
performance.mark('component-end');
performance.measure('component-duration', 'component-start', 'component-end');
```

---

*This concludes Part 1 of the comprehensive viva questions covering Angular 20 features and implementation. The document includes 35+ detailed questions with practical examples from your MentorMingle project.*

**Total Questions in Part 1: 35**

**Next Parts will cover:**
- Part 2: Python FastAPI Backend Architecture
- Part 3: Database Design & SQLAlchemy
- Part 4: Authentication & Security
- Part 5: API Design & Testing