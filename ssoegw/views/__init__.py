from .egroupeware_view import login_egroupware, auth_callback, get_user_info, dashboard, refresh_token, decode_token, infolog_list, create_infolog_on_egroupware, post_infolog_to_egroupware, edit_infolog_on_egroupware, upload_file_to_infolog_on_egroupware, infolog_links_list
from .employee import employee_list, add_employee_register, edit_employee_register, get_employee_info, update_profile
from .password_input import password_confirm
from .infolog import add_infolog_register, get_infolog_info, edit_infolog_register, create_infolog_link
from .group import group_view, add_group, edit_group, get_group_info
from .address import address_view, add_address, edit_address
from .user_role import user_role_view, add_user_role, edit_user_role
from .email_alias import email_alias_view, add_email_alias, edit_email_alias


__all__ = [
    login_egroupware, 
    auth_callback, 
    get_user_info, 
    dashboard, 
    refresh_token, 
    decode_token, 
    employee_list, 
    add_employee_register, 
    edit_employee_register, 
    get_employee_info,
    update_profile,
    infolog_list,
    password_confirm,
    create_infolog_on_egroupware,
    add_infolog_register,
    create_infolog_link,
    get_infolog_info,
    post_infolog_to_egroupware,
    edit_infolog_on_egroupware,
    upload_file_to_infolog_on_egroupware,
    edit_infolog_register,
    infolog_links_list,
    group_view,
    add_group,
    edit_group,
    get_group_info,
    address_view,
    add_address,
    edit_address,
    user_role_view,
    add_user_role,
    edit_user_role,
    email_alias_view,
    add_email_alias,
    edit_email_alias,
    ]