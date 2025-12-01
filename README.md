# Kinmel Ecommerce App

A comprehensive, secure, and scalable e-commerce platform built with Django and Django REST Framework, featuring advanced Amazon-like functionality for customers, traders, and administrators.

## 🚀 Features

### For Customers
- **User Registration & Authentication**: JWT-based secure authentication
- **Product Browsing**: Advanced search, filtering, and categorization
- **Shopping Cart**: Persistent cart with real-time updates
- **Order Management**: Complete order lifecycle with tracking
- **Reviews & Ratings**: Product reviews with Q&A functionality
- **Wishlist**: Save and manage favorite products
- **Customer Dashboard**: Order history, analytics, and account management
- **Notifications**: Real-time updates on orders and promotions

### For Traders
- **Trader Registration**: Document upload and verification system
- **Product Management**: Create, update, and manage product catalog
- **Inventory Tracking**: Stock management with low-stock alerts
- **Order Processing**: Manage orders and fulfillment
- **Analytics Dashboard**: Sales insights and performance metrics
- **Bulk Operations**: Efficient product and inventory management

### For Administrators
- **Trader Verification**: Review and approve trader applications
- **Product Approval**: Content moderation and quality control
- **User Management**: Comprehensive user administration
- **Analytics & Reporting**: Platform-wide insights and metrics
- **System Configuration**: Categories, brands, and platform settings

## 🛠 Technology Stack

- **Backend**: Django 4.2, Django REST Framework
- **Authentication**: JWT (djangorestframework-simplejwt)
- **Database**: SQLite (development), PostgreSQL (production ready)
- **File Storage**: Local storage (AWS S3 ready)
- **Email**: Django email backend
- **Frontend**: Bootstrap 5, HTML5, CSS3, JavaScript
- **API Documentation**: Built-in API explorer

## 📦 Installation

### Prerequisites
- Python 3.8+
- pip
- Virtual environment (recommended)

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/user-bhabuk/Kinmel-Ecommerce-App.git
   cd Kinmel-Ecommerce-App
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   # On Windows
   venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Create .env file and configure:
   SECRET_KEY=your-secret-key
   DEBUG=True
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_HOST_USER=your-email@gmail.com
   EMAIL_HOST_PASSWORD=your-app-password
   ```

5. **Run database migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Load sample data**
   ```bash
   python manage.py populate_sample_data
   ```

8. **Start development server**
   ```bash
   python manage.py runserver
   ```

## 🌐 API Endpoints

### Authentication
- `POST /api/auth/register/` - User registration
- `POST /api/auth/login/` - User login
- `POST /api/auth/logout/` - User logout
- `POST /api/auth/refresh/` - Refresh JWT token

### Products
- `GET /api/products/` - List products
- `GET /api/products/{id}/` - Product details
- `GET /api/products/categories/` - List categories
- `GET /api/products/brands/` - List brands

### Orders
- `GET /api/orders/cart/` - Get cart
- `POST /api/orders/cart/add/` - Add to cart
- `POST /api/orders/checkout/` - Checkout
- `GET /api/orders/` - Order history

### Traders
- `GET /api/traders/dashboard/` - Trader dashboard
- `GET /api/traders/products/` - Trader products
- `POST /api/traders/products/` - Create product

### Admin
- `GET /api/admin/dashboard/` - Admin dashboard
- `GET /api/admin/users/` - User management
- `GET /api/admin/products/` - Product management

## 🎨 Frontend

The application includes a responsive web interface built with Bootstrap 5:

- **Homepage**: `/` - Product showcase and navigation
- **API Documentation**: `/docs/` - Interactive API explorer
- **Admin Panel**: `/admin/` - Django admin interface

## 🔧 Configuration

### Email Settings
Configure email settings in `settings.py` for:
- Trader approval notifications
- Order confirmations
- Password reset emails

### File Upload
- Default: Local file storage
- Production: Configure AWS S3 in settings

### Database
- Development: SQLite
- Production: PostgreSQL (update DATABASE settings)

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run API tests
python test_api.py

# Run Django tests
python manage.py test

# Run specific app tests
python manage.py test products
```

## 📊 Sample Data

The application includes a management command to populate sample data:

```bash
python manage.py populate_sample_data
```

This creates:
- 6 product categories
- 6 brands
- 6 sample products
- Test user accounts

## 🔐 Security Features

- JWT-based authentication
- Role-based access control (Customer, Trader, Admin)
- File upload validation
- CSRF protection
- SQL injection prevention
- XSS protection

## 🚀 Deployment

### Production Checklist
1. Set `DEBUG = False`
2. Configure production database
3. Set up static file serving
4. Configure email backend
5. Set up file storage (AWS S3)
6. Configure domain and ALLOWED_HOSTS
7. Set up SSL/HTTPS
8. Configure monitoring and logging

### Environment Variables
```bash
SECRET_KEY=production-secret-key
DEBUG=False
DATABASE_URL=postgresql://user:pass@host:port/dbname
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_STORAGE_BUCKET_NAME=your-bucket
```

## 📈 Performance

- Database query optimization
- Pagination for large datasets
- Image optimization
- Caching ready (Redis/Memcached)
- CDN ready for static files

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue on GitHub
- Email: support@kinmel-ecommerce.com

## 🎯 Roadmap

- [ ] Mobile app (React Native)
- [ ] Advanced analytics
- [ ] Multi-vendor marketplace
- [ ] Payment gateway integration
- [ ] Real-time chat support
- [ ] Advanced search with Elasticsearch
- [ ] Recommendation engine
- [ ] Multi-language support

---

**Kinmel Ecommerce App** - Built with ❤️ using Django & DRF
"# kinmell_App" 
