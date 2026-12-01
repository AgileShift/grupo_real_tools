app_name = "grupo_real_tools"
app_title = "Grupo Real Tools"
app_publisher = "Agile Shift"
app_description = "Grupo Real Business Tools made for ERPNExt"
app_email = "dev@gruporeal.org"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": app_name,
		"logo": "/assets/grupo_real_tools/logo.png",
		"title": app_title,
		"route": "/desk/payment-settlement",
		# "has_permission": "grupo_real_tools.api.permission.has_app_permission",
		"sequence_id": 99
	}
]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `grupo_real_tools/dock/grupo_real_tools/grupo_real_tools.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include JS, CSS files in header of desk.html
# app_include_css = "/assets/grupo_real_tools/css/grupo_real_tools.css"
app_include_js = "grupo_real_tools.bundle.js"

# include JS, CSS files in header of web template
# web_include_css = "/assets/grupo_real_tools/css/grupo_real_tools.css"
# web_include_js = "/assets/grupo_real_tools/js/grupo_real_tools.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "grupo_real_tools/public/scss/website"

# include JS, CSS files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
page_js = {
	"point-of-sale": "public/js/page/point_of_sale.js"
}

# include js in doctype views
doctype_js = {
	"Payment Entry": "public/js/doctype/payment_entry.js"
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "grupo_real_tools/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Website user home page (by function)
# get_website_user_home_page = "grupo_real_tools.utils.get_home_page"

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
	"methods": [
		"grupo_real_tools.procurement.print_format.item_label_with_price.item_label_with_price.get_erpnext_price",
	],
	# "filters": "grupo_real_tools.utils.jinja_filters"
}

# Installation
# ------------

# before_install = "grupo_real_tools.install.before_install"
# after_install = "grupo_real_tools.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "grupo_real_tools.uninstall.before_uninstall"
# after_uninstall = "grupo_real_tools.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "grupo_real_tools.utils.before_app_install"
# after_app_install = "grupo_real_tools.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "grupo_real_tools.utils.before_app_uninstall"
# after_app_uninstall = "grupo_real_tools.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "grupo_real_tools_v16.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "grupo_real_tools.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "grupo_real_tools.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["grupo_real_tools_v16.search.awesomebar_results"]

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

# Document Events
# ---------------
# Hook on document methods and events

# standard_queries = {
# 	"Doctype": "grupo_real_tools.module.doctype.doctype_name.file.standard_queries",
# }

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"grupo_real_tools.tasks.all"
# 	],
# 	"daily": [
# 		"grupo_real_tools.tasks.daily"
# 	],
# 	"hourly": [
# 		"grupo_real_tools.tasks.hourly"
# 	],
# 	"weekly": [
# 		"grupo_real_tools.tasks.weekly"
# 	],
# 	"monthly": [
# 		"grupo_real_tools.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "grupo_real_tools.install.before_tests"

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
#   "Doctype": "grupo_real_tools.overrides.CustomToDo"
# }

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "grupo_real_tools.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "grupo_real_tools.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "grupo_real_tools.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["grupo_real_tools.utils.before_request"]
# after_request = ["grupo_real_tools.utils.after_request"]

# Job Events
# ----------
# before_job = ["grupo_real_tools.utils.before_job"]
# after_job = ["grupo_real_tools.utils.after_job"]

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
# 	"grupo_real_tools.auth.validate"
# ]

# on_social_login = "grupo_real_tools_v16.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
export_python_type_annotations = True

# Require all whitelisted methods to have type annotations
require_type_annotated_api_methods = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30 # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
ignore_translatable_strings_from = ["frappe", "erpnext", "hrms"]

# Extend Bootinfo
# extend_bootinfo = "grupo_real_tools.boot.boot_session"

# Doctypes for Global Search
# global_search_doctypes = {}

# Fixtures
# fixtures = []
