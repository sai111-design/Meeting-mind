import re
import os

html_files = {
    'MeetingList': 'Agent/screen1.html',
    'MeetingUpload': 'Agent/screen2.html',
    'MeetingDetail': 'Agent/screen3.html'
}

def html_to_jsx(html):
    html = html.replace('class=', 'className=')
    html = html.replace('for=', 'htmlFor=')
    html = re.sub(r'<img(.*?)(?<!/)>', r'<img\1 />', html)
    html = re.sub(r'<input(.*?)(?<!/)>', r'<input\1 />', html)
    html = re.sub(r'<br(.*?)(?<!/)>', r'<br\1 />', html)
    html = re.sub(r'<hr(.*?)(?<!/)>', r'<hr\1 />', html)
    # Fix inline styles
    html = re.sub(r'style="([^"]*)"', lambda m: 'style={{' + ', '.join([f"'{k.strip()}': '{v.strip()}'" for k, v in [p.split(':', 1) for p in m.group(1).split(';') if ':' in p]]) + '}}', html)
    return html

for comp, file in html_files.items():
    with open(file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    match = re.search(r'<main[^>]*>(.*?)</main>', content, re.DOTALL)
    if not match:
        continue
    main_content = match.group(1)
    
    jsx = html_to_jsx(main_content)
    
    output = f"""import React from 'react';
import './{comp}.css';

export default function {comp}() {{
    return (
        <main className="relative z-10 flex-grow max-w-7xl w-full mx-auto px-4 md:px-8 py-6 pb-24">
            {jsx}
        </main>
    );
}}
"""
    
    with open(f'frontend/src/components/{comp}.jsx', 'w', encoding='utf-8') as f:
        f.write(output)

print('Converted HTML to JSX')
