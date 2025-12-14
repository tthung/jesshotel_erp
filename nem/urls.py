from django.urls import path, include
from nem import views
from rest_framework.routers import DefaultRouter

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

app_name = "nem"

router = DefaultRouter()
router.register(r'locations', views.LocationViewSet)
router.register(r'restaurants', views.RestaurantViewSet)
router.register(r'tables', views.TableViewSet)
router.register(r'discounts', views.DiscountViewSet)
router.register(r'dotykacka-tables', views.DotykackaTableViewSet)


urlpatterns = [
    path('dotykacka-product-list/', views.DotykackaProductListView.as_view(), name='dotykacka_product_list'),  # API để lấy tất cả sản phẩm
    path('dotykacka-category-list/', views.DotykackaCategoryListView.as_view(), name='dotykacka_category_list'),  # API để lấy tất cả danh mục
    path("create-order-to-pos/<int:table_id>/", views.CreateOrderToPOSView.as_view(), name="create_order_to_pos"),
    path("add-new-items-to-pos-order/<int:table_id>/", views.AddItemsToPOSOrderView.as_view(), name="add_items_to_pos_order"),
    path("issue-and-pay-order/<int:table_id>/", views.IssueAndPayOrderToPOSView.as_view(), name="issue_and_pay_order"),
    path("close-table-bill/<int:table_id>/", views.CloseTableBillView.as_view(), name="close_table_bill"),
    path('join-table/', views.JoinTableView.as_view(), name='join_table'),
    path('table-by-name/<str:name>/', views.table_by_name, name='table_by_name'),
    path('confirm-guest/', views.ConfirmGuestView.as_view(), name='confirm_guest'),
    path('add-item/', views.AddOrderItemView.as_view(), name='add_item'),
    path('table-orders/<int:table_id>/', views.TableOrdersView.as_view(), name='table_orders'),
    path('table-info/<int:table_id>/', views.TableInfoView.as_view(), name='table_info'),
    path("guests-in-table/<int:table_id>/", views.GuestsInTableView.as_view(), name='guests_in_table'),
    path("manage-active-table-orders/", views.ManageActiveTableOrdersView.as_view(), name='manage_active_table_orders'),
    path("table-order-detail/<int:table_id>/", views.TableOrderDetailView.as_view(), name='table_order_detail'),
    path("cancel-order/<int:table_id>/", views.CancelOrderView.as_view(), name='cancel_order'),
    path('user/', views.UserView.as_view(), name='user'),  # View user
    path('me/', views.MeView.as_view(), name='me'),  # View me
    path("order-item-information/<int:pk>/", views.OrderItemInformationView.as_view(), name='order_item_information'),
    path("apply-discount/<int:table_id>/", views.ApplyDiscountToTable.as_view(), name='apply_discount_to_table'),
    path('', include(router.urls)),
    path("token/", views.CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("pay-bill/<int:table_id>/", views.create_payment, name="create_payment"),
    path("payment-status/", views.payment_status, name="payment_status"),
    path("payment-return/", views.payment_return, name="payment_return"),
    path("p24-manual-finalize/", views.p24_manual_finalize, name="p24_manual_finalize"),
    path('table-qr/<int:table_id>/', views.table_qr_by_id, name='table_qr_by_id'),
    path('table-qr/by-name/<str:name>/', views.table_qr_by_name, name='table_qr_by_name'),
    path('claim-table/<int:table_id>/', views.ClaimTableView.as_view(), name='claim_table'),
    path('unclaim-table/<int:table_id>/', views.UnclaimTableView.as_view(), name='unclaim_table'),
]