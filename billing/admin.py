from django.contrib import admin

from .models import Contract, ContractModificationRequest, Invoice, Payment


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ('recorded_at',)


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ('customer', 'contractor', 'service_level', 'payment_status', 'is_active', 'monthly_fee')
    list_filter = ('service_level', 'payment_status', 'is_active')
    search_fields = ('customer__first_name', 'customer__last_name', 'contractor__username')


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'contract', 'period_start', 'period_end', 'amount', 'status', 'due_date')
    list_filter = ('status', 'due_date')
    search_fields = ('contract__customer__first_name', 'contract__customer__last_name', 'contract__contractor__username')
    inlines = (PaymentInline,)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'amount', 'method', 'reference', 'recorded_by', 'recorded_at')
    list_filter = ('method', 'recorded_at')
    search_fields = ('reference', 'invoice__contract__customer__first_name', 'invoice__contract__customer__last_name')
    readonly_fields = ('recorded_at',)


@admin.register(ContractModificationRequest)
class ContractModificationRequestAdmin(admin.ModelAdmin):
    list_display = ('contract', 'requested_by', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('contract__customer__first_name', 'contract__customer__last_name', 'requested_by__username', 'request_text')
