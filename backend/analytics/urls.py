from django.urls import path
from .views import WinnersPerPOSView, WinnersPerRangeView, WinnersPerDayView, POSStatisticsView, TotalPlaysView, GiftClaimsView, GiftStockLevelsView, GiftStockHistoryView, GiftStatisticsView, DailyReportDownloadView

urlpatterns = [
    path('winners-per-pos/', WinnersPerPOSView.as_view(), name='winners-per-pos'),
    path('winners-per-range/', WinnersPerRangeView.as_view(), name='winners-per-range'),
    path('winners-per-day/', WinnersPerDayView.as_view(), name='winners-per-day'),
    path('pos-statistics/', POSStatisticsView.as_view(), name='pos-statistics'),
    path('total-plays/', TotalPlaysView.as_view(), name='total-plays'),
    path('gift-claims/', GiftClaimsView.as_view(), name='gift-claims'),
    path('gift-stock-levels/', GiftStockLevelsView.as_view(), name='gift-stock-levels'),
    path('gift-stock-history/', GiftStockHistoryView.as_view(), name='gift-stock-history'),
    path('gift-statistics/', GiftStatisticsView.as_view(), name='gift-statistics'),
    path('report/', DailyReportDownloadView.as_view(), name='report'),
    path('report/<str:date>/', DailyReportDownloadView.as_view(), name='report-with-date'),
]
