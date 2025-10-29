# CivicEye Testing Documentation

This document provides comprehensive information about the testing infrastructure and test suites implemented for the CivicEye platform.

## Overview

The CivicEye platform includes a comprehensive test suite covering:

- **Backend Unit Tests**: Testing individual services, models, and utilities
- **Backend Integration Tests**: Testing API endpoints and database interactions
- **Frontend Component Tests**: Testing React components in isolation
- **End-to-End Tests**: Testing complete user workflows
- **Performance Tests**: Load testing and performance validation

## Test Structure

```
├── backend/
│   ├── tests/
│   │   ├── conftest.py              # Test configuration and fixtures
│   │   ├── test_services.py         # Unit tests for services
│   │   ├── test_models.py           # Unit tests for Pydantic models
│   │   ├── test_api_endpoints.py    # Integration tests for API endpoints
│   │   └── test_reports_smoke.py    # Existing smoke tests
│   ├── pytest.ini                  # Pytest configuration
│   ├── requirements-test.txt        # Test dependencies
│   └── run_tests.py                 # Test runner script
│
├── frontend/
│   ├── src/
│   │   ├── components/__tests__/    # Component unit tests
│   │   │   ├── ReportForm.test.jsx
│   │   │   ├── ReportList.test.jsx
│   │   │   ├── MapView.test.jsx
│   │   │   └── AuthModal.test.jsx
│   │   └── test/
│   │       ├── setup.js             # Test setup configuration
│   │       ├── utils/test-utils.jsx # Custom testing utilities
│   │       ├── mocks/               # API mocks and handlers
│   │       └── e2e/                 # End-to-end tests
│   ├── vite.config.test.js          # Vitest configuration
│   └── run_tests.js                 # Frontend test runner
│
└── README_TESTING.md                # This documentation
```

## Backend Testing

### Prerequisites

```bash
cd backend
pip install -r requirements-test.txt
```

### Running Backend Tests

#### Using the Test Runner Script

```bash
# Run all tests
python run_tests.py

# Run only unit tests
python run_tests.py --type unit

# Run only integration tests
python run_tests.py --type integration

# Generate coverage report
python run_tests.py --type coverage

# Run specific test
python run_tests.py --test tests/test_services.py::TestComplaintService::test_update_complaint_status_success
```

#### Using Pytest Directly

```bash
# Run all tests with coverage
pytest tests/ --cov=. --cov-report=html --cov-report=term-missing

# Run specific test file
pytest tests/test_services.py -v

# Run tests with specific markers
pytest -m unit tests/
pytest -m integration tests/
```

### Backend Test Categories

#### Unit Tests (`test_services.py`, `test_models.py`)

- **ComplaintService**: Status transitions, validation, statistics
- **LocationService**: Coordinate validation, geocoding
- **FileService**: File upload validation, security scanning
- **CacheService**: Redis operations, cache invalidation
- **Pydantic Models**: Data validation, serialization

#### Integration Tests (`test_api_endpoints.py`)

- **Complaint Endpoints**: CRUD operations, file uploads, filtering
- **Authentication**: Registration, login, token management
- **Location Services**: Geocoding, reverse geocoding
- **Admin Endpoints**: Statistics, user management

### Test Fixtures and Utilities

The `conftest.py` file provides:

- **Database Fixtures**: In-memory SQLite for isolated testing
- **Authentication Fixtures**: Mock users and tokens
- **Mock Services**: Location service, file service, notifications
- **Test Data Factories**: Complaint and user data generation

## Frontend Testing

### Prerequisites

```bash
cd frontend
npm install
```

### Running Frontend Tests

#### Using the Test Runner Script

```bash
# Run all tests
node run_tests.js

# Run only component tests
node run_tests.js --type unit

# Run end-to-end tests
node run_tests.js --type e2e

# Generate coverage report
node run_tests.js --type coverage

# Run in watch mode
node run_tests.js --type watch

# Run specific test file
node run_tests.js --test src/components/__tests__/ReportForm.test.jsx
```

#### Using Vitest Directly

```bash
# Run all tests
npm test

# Run tests in watch mode
npm run test:watch

# Generate coverage
npm run test:coverage
```

### Frontend Test Categories

#### Component Tests

- **ReportForm**: Form validation, file uploads, GPS integration
- **ReportList**: Filtering, pagination, search functionality
- **MapView**: Map rendering, markers, clustering
- **AuthModal**: Login/registration flows, validation

#### End-to-End Tests

- **Complaint Submission**: Complete workflow from form to submission
- **User Authentication**: Registration, login, logout, profile management

### Testing Utilities

The frontend includes custom testing utilities:

- **Custom Render**: Wraps components with necessary providers
- **Mock Factories**: Generate test data for complaints, users, files
- **API Mocking**: MSW handlers for consistent API responses
- **Authentication Helpers**: Mock authenticated and admin users

## Test Coverage Goals

### Backend Coverage Targets

- **Services**: 90%+ coverage
- **Models**: 95%+ coverage (validation logic)
- **API Endpoints**: 85%+ coverage
- **Overall**: 85%+ coverage

### Frontend Coverage Targets

- **Components**: 80%+ coverage
- **Utilities**: 90%+ coverage
- **Critical Flows**: 100% coverage (E2E)
- **Overall**: 75%+ coverage

## Running All Tests

### Complete Test Suite

```bash
# Backend tests
cd backend && python run_tests.py --type coverage

# Frontend tests
cd frontend && node run_tests.js --type coverage
```

### Continuous Integration

The test suite is designed to run in CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Run Backend Tests
  run: |
    cd backend
    pip install -r requirements-test.txt
    python run_tests.py --type coverage

- name: Run Frontend Tests
  run: |
    cd frontend
    npm ci
    node run_tests.js --type coverage
```

## Test Data and Fixtures

### Backend Test Data

- **Users**: Regular users, admin users, with various roles
- **Complaints**: Different categories, statuses, priorities
- **Files**: Mock file uploads with various types and sizes
- **Locations**: Valid and invalid coordinates, addresses

### Frontend Test Data

- **Mock API Responses**: Consistent data for all endpoints
- **File Uploads**: Simulated file objects for testing
- **Geolocation**: Mocked GPS coordinates and permissions
- **Authentication States**: Various user roles and permissions

## Performance Testing

### Load Testing (Backend)

```bash
# Install load testing tools
pip install locust

# Run load tests
locust -f tests/load_tests.py --host=http://localhost:8000
```

### Performance Testing (Frontend)

```bash
# Install Lighthouse CI
npm install -g @lhci/cli

# Run performance tests
lhci autorun
```

## Debugging Tests

### Backend Debugging

```bash
# Run tests with debugging
pytest tests/ -v -s --pdb

# Run specific test with output
pytest tests/test_services.py::TestComplaintService::test_update_complaint_status_success -v -s
```

### Frontend Debugging

```bash
# Run tests with debugging
node run_tests.js --type unit --test src/components/__tests__/ReportForm.test.jsx

# Use Vitest UI for interactive debugging
npx vitest --ui
```

## Best Practices

### Writing Tests

1. **Arrange-Act-Assert**: Structure tests clearly
2. **Descriptive Names**: Test names should describe the scenario
3. **Isolated Tests**: Each test should be independent
4. **Mock External Dependencies**: Use mocks for external services
5. **Test Edge Cases**: Include error conditions and boundary cases

### Test Maintenance

1. **Keep Tests Updated**: Update tests when code changes
2. **Remove Obsolete Tests**: Clean up tests for removed features
3. **Refactor Test Code**: Apply same quality standards as production code
4. **Monitor Coverage**: Maintain coverage targets
5. **Review Test Failures**: Investigate and fix failing tests promptly

## Troubleshooting

### Common Issues

#### Backend Tests

- **Database Issues**: Ensure test database is properly isolated
- **Import Errors**: Check Python path and module imports
- **Mock Issues**: Verify mock configurations and return values

#### Frontend Tests

- **Component Rendering**: Check for missing providers or context
- **Async Operations**: Use proper async/await patterns
- **Mock API Calls**: Ensure MSW handlers are properly configured

### Getting Help

1. Check test output for specific error messages
2. Review test configuration files
3. Verify dependencies are installed correctly
4. Check for conflicting test data or state

## Future Enhancements

### Planned Improvements

1. **Visual Regression Testing**: Screenshot comparison for UI components
2. **Accessibility Testing**: Automated a11y testing
3. **Cross-Browser Testing**: Multi-browser E2E tests
4. **API Contract Testing**: Schema validation testing
5. **Security Testing**: Automated security vulnerability scanning

### Test Automation

1. **Pre-commit Hooks**: Run tests before commits
2. **Pull Request Validation**: Automated test runs on PRs
3. **Deployment Testing**: Post-deployment smoke tests
4. **Performance Monitoring**: Continuous performance testing

This comprehensive test suite ensures the reliability, maintainability, and quality of the CivicEye platform across all components and user workflows.