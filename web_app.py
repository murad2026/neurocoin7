"""
NeuroCoin Web Application - MVP с пользовательской системой
"""
import os
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_cors import CORS
from flask_wtf.csrf import CSRFProtect
from datetime import datetime, timedelta
import requests
from app.user_db import user_db, SubscriptionPlan, SubscriptionStatus
from app.crypto_payments import tron_payment_system, PaymentStatus
from app.validators import validate_email, validate_password, validate_tx_hash, sanitize_input

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
csrf = CSRFProtect(app)
CORS(app)

# Исключаем API endpoints из CSRF защиты
csrf.exempt('/api/copilot/analyze')
csrf.exempt('/api/copilot/chat')
csrf.exempt('/api/get-plan')

# Конфигурация
API_BASE_URL = os.getenv('API_BASE_URL', 'https://neurocoin-api.onrender.com')
STRIPE_PUBLISHABLE_KEY = os.getenv('STRIPE_PUBLISHABLE_KEY', '')
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY', '')

# Вспомогательные функции
def login_required(f):
    """Декоратор для проверки авторизации"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    """Получить текущего пользователя из сессии"""
    if 'user_id' in session:
        return user_db.get_user_by_id(session['user_id'])
    return None

@app.context_processor
def inject_user():
    """Добавить пользователя в контекст шаблонов"""
    return {'current_user': get_current_user()}

# Маршруты
@app.route('/')
def index():
    """Главная страница - доступна всем"""
    user = get_current_user()
    
    # Получаем демо-планы для показа (старые планы)
    try:
        response = requests.get(f"{API_BASE_URL}/api/recent_plans", timeout=10)
        if response.status_code == 200:
            all_plans = response.json().get('plans', [])
            # Показываем только старые планы (больше 24 часов)
            from datetime import datetime
            day_ago = int((datetime.now() - timedelta(hours=24)).timestamp())
            demo_plans = [plan for plan in all_plans if plan.get('created_at', 0) < day_ago][:3]
        else:
            demo_plans = []
    except:
        demo_plans = []
    
    return render_template('index.html', demo_plans=demo_plans, user=user)

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Регистрация пользователя"""
    if request.method == 'POST':
        email = sanitize_input(request.form['email'].strip().lower())
        password = request.form['password']
        password_confirm = request.form['password_confirm']
        
        # Валидация email
        email_valid, email_error = validate_email(email)
        if not email_valid:
            flash(email_error, 'error')
            return render_template('register.html')
        
        # Валидация пароля
        password_valid, password_error = validate_password(password)
        if not password_valid:
            flash(password_error, 'error')
            return render_template('register.html')
        
        if password != password_confirm:
            flash('Пароли не совпадают', 'error')
            return render_template('register.html')
        
        # Создание пользователя
        user = user_db.create_user(email, password)
        if user:
            session['user_id'] = user.id
            flash('Регистрация успешна! Добро пожаловать в NeuroCoin!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Пользователь с таким email уже существует', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Вход в систему"""
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        
        user = user_db.authenticate_user(email, password)
        if user:
            session['user_id'] = user.id
            flash('Добро пожаловать!', 'success')
            
            # Перенаправление на запрошенную страницу или дашборд
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Неверный email или пароль', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Выход из системы"""
    session.clear()
    flash('Вы успешно вышли из системы', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    """Дашборд - доступен всем, но с ограничениями для гостей"""
    user = get_current_user()
    
    if not user:
        # Гостевой режим - показываем заблюренные планы
        return guest_dashboard()
    
    # Авторизованный пользователь
    subscription = user_db.get_user_subscription(user.id)
    stats = user_db.get_user_stats(user.id)
    
    # Получаем последние торговые планы из API
    try:
        response = requests.get(f"{API_BASE_URL}/api/recent_plans", timeout=10)
        if response.status_code == 200:
            recent_plans = response.json().get('plans', [])
            # Для авторизованных пользователей убираем все блюры
            for plan in recent_plans:
                plan['is_blurred'] = False
        else:
            recent_plans = []
    except:
        recent_plans = []
    
    # Проверяем, может ли пользователь получать планы сегодня
    can_receive = user_db.can_receive_plan(user.id)
    
    return render_template('dashboard.html', 
                         user=user, 
                         subscription=subscription,
                         stats=stats,
                         recent_plans=recent_plans[:5],  # Показываем последние 5
                         can_receive=can_receive,
                         is_guest=False)

def guest_dashboard():
    """Гостевой дашборд с заблюренными свежими планами"""
    try:
        response = requests.get(f"{API_BASE_URL}/api/recent_plans", timeout=10)
        if response.status_code == 200:
            all_plans = response.json().get('plans', [])
            
            # Разделяем на свежие (заблюрить) и старые (показать)
            from datetime import datetime
            day_ago = int((datetime.now() - timedelta(hours=24)).timestamp())
            
            print(f"DEBUG: Current timestamp: {int(datetime.now().timestamp())}")
            print(f"DEBUG: Day ago timestamp: {day_ago}")
            print(f"DEBUG: Total plans: {len(all_plans)}")
            
            fresh_plans = []
            old_plans = []
            
            for plan in all_plans:
                plan_time = plan.get('created_at', 0)
                print(f"DEBUG: Plan {plan.get('symbol')} created at {plan_time} ({'fresh' if plan_time >= day_ago else 'old'})")
                
                if plan_time >= day_ago:
                    plan['is_blurred'] = True
                    fresh_plans.append(plan)
                else:
                    plan['is_blurred'] = False  # Явно помечаем как не заблюренные
                    old_plans.append(plan)
            
            # Берем только первые 3 свежих и 3 старых
            fresh_plans = fresh_plans[:3]
            old_plans = old_plans[:3]
            
            recent_plans = fresh_plans + old_plans
            print(f"DEBUG: Fresh plans: {len(fresh_plans)}, Old plans: {len(old_plans)}")
        else:
            recent_plans = []
            print(f"DEBUG: API error: {response.status_code}")
    except Exception as e:
        recent_plans = []
        print(f"DEBUG: Exception: {e}")
    
    # Фейковая статистика для мотивации
    fake_stats = {
        'total_plans': 0,
        'plans_last_7_days': 0,
        'plans_per_day': 3,
        'subscription_days': '∞'
    }
    
    return render_template('dashboard.html',
                         user=None,
                         subscription=None,
                         stats=fake_stats,
                         recent_plans=recent_plans,
                         can_receive=False,
                         is_guest=True)

@app.route('/subscription')
@login_required
def subscription():
    """Страница управления подпиской"""
    user = get_current_user()
    subscription = user_db.get_user_subscription(user.id)
    
    return render_template('subscription.html', 
                         user=user, 
                         subscription=subscription,
                         stripe_key=STRIPE_PUBLISHABLE_KEY)

@app.route('/upgrade-to-pro')
@login_required
def upgrade_to_pro():
    """Страница апгрейда до Pro"""
    user = get_current_user()
    subscription = user_db.get_user_subscription(user.id)
    
    # Если уже Pro, перенаправляем
    if subscription and subscription.plan_type == SubscriptionPlan.PRO:
        flash('У вас уже есть Pro подписка!', 'info')
        return redirect(url_for('subscription'))
    
    return render_template('upgrade.html', 
                         user=user,
                         stripe_key=STRIPE_PUBLISHABLE_KEY)

@app.route('/crypto-payment')
@login_required
def crypto_payment():
    """Создание крипто-платежа"""
    user = get_current_user()
    subscription = user_db.get_user_subscription(user.id)
    
    # Если уже Pro, перенаправляем
    if subscription and subscription.plan_type == SubscriptionPlan.PRO:
        flash('У вас уже есть Pro подписка!', 'info')
        return redirect(url_for('subscription'))
    
    # Создаем новый платеж
    payment = tron_payment_system.create_payment(user.id)
    
    return render_template('crypto_payment.html', 
                         user=user,
                         payment=payment)

@app.route('/confirm-payment/<payment_id>', methods=['POST'])
@login_required
def confirm_payment(payment_id):
    """Подтверждение крипто-платежа"""
    user = get_current_user()
    tx_hash = sanitize_input(request.form.get('tx_hash', '').strip())
    
    # Валидация хеша транзакции
    tx_valid, tx_error = validate_tx_hash(tx_hash)
    if not tx_valid:
        flash(tx_error, 'error')
        return redirect(url_for('crypto_payment'))
    
    if not tx_hash:
        flash('Пожалуйста, введите хеш транзакции', 'error')
        return redirect(url_for('crypto_payment'))
    
    # Проверяем, что платеж принадлежит текущему пользователю
    payment = tron_payment_system.get_payment(payment_id)
    if not payment or payment.user_id != user.id:
        flash('Платеж не найден', 'error')
        return redirect(url_for('subscription'))
    
    # Подтверждаем платеж с детальной проверкой
    try:
        result = tron_payment_system.confirm_payment_detailed(payment_id, tx_hash)
        
        if result['success']:
            flash('🎉 Платеж подтвержден! Pro подписка активирована на 30 дней!', 'success')
            return redirect(url_for('dashboard'))
        else:
            # Показываем конкретную причину ошибки
            error_msg = result.get('error', 'Неизвестная ошибка')
            flash(f'❌ Ошибка подтверждения: {error_msg}', 'error')
            return redirect(url_for('crypto_payment'))
            
    except Exception as e:
        flash(f'❌ Технический сбой: {str(e)}', 'error')
        return redirect(url_for('crypto_payment'))

@app.route('/payment-status/<payment_id>')
@login_required
def payment_status(payment_id):
    """Статус платежа"""
    user = get_current_user()
    payment = tron_payment_system.get_payment(payment_id)
    
    if not payment or payment.user_id != user.id:
        return jsonify({'error': 'Payment not found'}), 404
    
    return jsonify({
        'id': payment.id,
        'status': payment.status.value,
        'amount': payment.amount_usdt,
        'expires_at': payment.expires_at.isoformat(),
        'confirmed_at': payment.confirmed_at.isoformat() if payment.confirmed_at else None
    })

@app.route('/api/get-plan')
@login_required
def api_get_plan():
    """API для получения нового торгового плана"""
    user = get_current_user()
    
    # Проверяем лимиты
    if not user_db.can_receive_plan(user.id):
        subscription = user_db.get_user_subscription(user.id)
        if subscription.plan_type == SubscriptionPlan.FREE:
            return jsonify({
                'success': False, 
                'message': 'Достигнут дневной лимит (3 плана). Обновитесь до Pro для безлимитного доступа!'
            }), 429
        else:
            return jsonify({
                'success': False, 
                'message': 'Ваша Pro подписка истекла. Пожалуйста, продлите подписку.'
            }), 403
    
    # Получаем план из API
    try:
        response = requests.get(f"{API_BASE_URL}/api/trade_plan", timeout=15)
        if response.status_code == 200:
            plan_data = response.json()
            
            # Записываем доставку плана
            plan_id = f"{plan_data['data']['symbol']}_{int(datetime.now().timestamp())}"
            user_db.record_plan_delivery(user.id, plan_id, plan_data['data']['symbol'])
            
            return jsonify({
                'success': True,
                'plan': plan_data['data']
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Ошибка получения плана. Попробуйте позже.'
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'message': 'Сервис временно недоступен'
        }), 500

@app.route('/api/user-stats')
@login_required
def api_user_stats():
    """API для получения статистики пользователя"""
    user = get_current_user()
    stats = user_db.get_user_stats(user.id)
    
    return jsonify(stats)

@app.route('/health')
def health():
    """Проверка здоровья сервиса"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0-mvp'
    })

@app.route('/about')
def about():
    """Страница о проекте"""
    return render_template('about.html')

@app.route('/feedback')
def feedback():
    """Страница обратной связи"""
    return render_template('feedback.html')

@app.route('/disclaimer')
def disclaimer():
    """Дисклеймер о рисках торговли"""
    return render_template('disclaimer.html')

@app.route('/start-trial')
@login_required
def start_trial():
    """Активация 7-дневного trial периода"""
    user = get_current_user()
    subscription = user_db.get_user_subscription(user.id)
    
    # Проверяем, может ли пользователь активировать trial
    if subscription and subscription.plan_type != SubscriptionPlan.FREE:
        flash('Trial доступен только для бесплатных аккаунтов', 'error')
        return redirect(url_for('subscription'))
    
    # Активируем trial
    if user_db.activate_trial(user.id):
        flash('🎉 Trial активирован на 7 дней! Наслаждайтесь безлимитными планами!', 'success')
        
        # Отслеживаем событие в аналитике
        return redirect(url_for('dashboard') + '?trial_activated=1')
    else:
        flash('❌ Не удалось активировать trial. Возможно, вы уже использовали trial ранее.', 'error')
    
    return redirect(url_for('subscription'))

# === COPILOT API ===
@app.route('/api/copilot/analyze', methods=['POST'])
def copilot_analyze():
    """Анализ торгового плана через Copilot"""
    from app.copilot import copilot
    
    try:
        plan_data = request.get_json()
        if not plan_data:
            return jsonify({'error': 'No plan data provided'}), 400
        
        analysis = copilot.analyze_plan(plan_data)
        return jsonify({
            'status': 'success',
            'analysis': analysis
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/copilot/chat', methods=['POST'])
def copilot_chat():
    """Чат с AI Copilot"""
    from app.copilot import copilot
    
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        plan_context = data.get('plan_context')
        
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400
        
        response = copilot.chat_response(user_message, plan_context)
        return jsonify({
            'status': 'success',
            'response': response,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Обработчики ошибок
@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    # Создаем директорию для шаблонов, если её нет
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    try:
        port = int(os.getenv('PORT', 5000))
    except (ValueError, TypeError):
        port = 5000
    
    app.run(host='0.0.0.0', debug=True, port=port)
