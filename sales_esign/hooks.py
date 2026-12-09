app_name = "sales_esign"
app_title = "Sales Esign"
app_publisher = "Laida L"
app_description = "App for Sales signing order"
app_email = "laida.avenia@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "sales_esign",
# 		"logo": "/assets/sales_esign/logo.png",
# 		"title": "Sales Esign",
# 		"route": "/sales_esign",
# 		"has_permission": "sales_esign.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/sales_esign/css/sales_esign.css"
# app_include_js = "/assets/sales_esign/js/sales_esign.js"

# include js, css files in header of web template
# web_include_css = "/assets/sales_esign/css/sales_esign.css"
# web_include_js = "/assets/sales_esign/js/sales_esign.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "sales_esign/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {"Sales Order": "public/js/sales_order.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "sales_esign/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "sales_esign.utils.jinja_methods",
# 	"filters": "sales_esign.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "sales_esign.install.before_install"
# after_install = "sales_esign.install.after_install"
after_install = "sales_esign.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "sales_esign.uninstall.before_uninstall"
# after_uninstall = "sales_esign.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "sales_esign.utils.before_app_install"
# after_app_install = "sales_esign.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "sales_esign.utils.before_app_uninstall"
# after_app_uninstall = "sales_esign.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "sales_esign.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

doc_events = {
	"Sales Order": {
		"validate": "sales_esign.overrides.sales_order.validate",
		"before_submit": "sales_esign.overrides.sales_order.before_submit",
		"on_submit": "sales_esign.overrides.sales_order.on_submit",
		"before_update_after_submit": "sales_esign.overrides.sales_order.before_update_after_submit",
		"on_update_after_submit": "sales_esign.overrides.sales_order.on_update_after_submit",
		"before_cancel": "sales_esign.overrides.sales_order.before_cancel",
		"on_cancel": "sales_esign.overrides.sales_order.on_cancel",
	},
	"Payment Entry": {
		"on_cancel": "sales_esign.overrides.payment_entry.on_cancel",
	},
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"sales_esign.tasks.all"
# 	],
# 	"daily": [
# 		"sales_esign.tasks.daily"
# 	],
# 	"hourly": [
# 		"sales_esign.tasks.hourly"
# 	],
# 	"weekly": [
# 		"sales_esign.tasks.weekly"
# 	],
# 	"monthly": [
# 		"sales_esign.tasks.monthly"
# 	],
# }

scheduler_events = {
	"hourly": [
		"sales_esign.tasks.expire_agreements",
		"sales_esign.tasks.expire_payment_links",
		"sales_esign.tasks.timeout_pending_attempts",
	],
}

# Testing
# -------

# before_tests = "sales_esign.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "sales_esign.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "sales_esign.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["sales_esign.utils.before_request"]
# after_request = ["sales_esign.utils.after_request"]

# Job Events
# ----------
# before_job = ["sales_esign.utils.before_job"]
# after_job = ["sales_esign.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"sales_esign.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


# Fixtures
# --------
# Sales Order customizations stored in the database

fixtures = [
	{"dt": "Custom Field", "filters": [["module", "=", "Sales Esign"]]},
	{"dt": "Property Setter", "filters": [["module", "=", "Sales Esign"]]},
	# Workflow State / Workflow Action Master records are created in install.py (after_install)
	{"dt": "Workflow", "filters": [["name", "=", "Sales Order Approval"]]},
]
