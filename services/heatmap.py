"""
services/heatmap.py — Generates GitHub-style heatmaps for user activity.
"""
import io
import pandas as pd
import calplot
import matplotlib.pyplot as plt

def generate_heatmap_bytes(data_dict: dict, title: str, cmap: str = "Greens", vmax: float = None) -> bytes:
    """
    Generates a calendar heatmap and returns the image as bytes.
    
    data_dict: Dict mapping datetime.date to a float value.
    title: The title of the plot.
    cmap: The matplotlib colormap to use.
    vmax: Absolute maximum value for color normalization. If None, calculates from data.
    """
    import datetime
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import logging

    # Silence matplotlib font warnings
    logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)

    if not data_dict:
        today = datetime.date.today()
        data_dict = {today: 0}

    # We only want the last 30 days
    today = datetime.date.today()
    start_date = today - datetime.timedelta(days=29)
    
    # Generate all dates for the last 30 days
    date_list = [start_date + datetime.timedelta(days=i) for i in range(30)]
    
    fig, ax = plt.subplots(figsize=(10, 2.5))
    
    # We will plot columns=weeks, rows=day of week (0=Mon, 6=Sun)
    # To align them, we calculate the week offset from the start_date
    start_week = start_date.isocalendar()[1]
    
    import matplotlib.patches as patches
    
    # Pick a colormap
    cmap_obj = plt.get_cmap(cmap)
    
    # Find max value for normalization
    if vmax is not None:
        max_val = vmax
    else:
        max_val = max([data_dict.get(d, 0) for d in date_list]) if data_dict else 1
        if max_val == 0: max_val = 1
    
    for d in date_list:
        # Check if we have data for this date
        if d not in data_dict:
            color = "#ebedf0" # GitHub empty gray
            val = 0
        else:
            val = data_dict[d]
            # If it's a relative scale (vmax is None) and val is 0, we can color it gray
            if vmax is None and val == 0:
                color = "#ebedf0"
            else:
                # If absolute scale (vmax is provided), use it directly for cmap.
                # If relative, scale from 0.2 to 1.0 to avoid too light colors.
                if vmax is not None:
                    norm_val = val / max_val
                else:
                    norm_val = 0.2 + (val / max_val) * 0.8
                    
                color = cmap_obj(norm_val)
            
        # Calculate x (week offset) and y (day of week)
        day_of_week = d.weekday() # 0-6
        # Week offset relative to start_date
        days_since_start = (d - start_date).days
        # Shift based on start_date's weekday so Monday starts a new column
        x_col = (days_since_start + start_date.weekday()) // 7
        y_row = 6 - day_of_week # Invert Y so Monday is at the top
            
        rect = patches.Rectangle((x_col, y_row), 0.8, 0.8, linewidth=1, edgecolor='#1b1f231a', facecolor=color)
        ax.add_patch(rect)
        
        # Add day number text inside (optional, but nice)
        text_color = 'white' if (d in data_dict and (vmax is not None or val > 0)) else 'black'
        # For RdYlGn, middle values are yellow which is light, so use black text for visibility
        if vmax is not None and val == 0.5:
            text_color = 'black'
            
        ax.text(x_col + 0.4, y_row + 0.4, str(d.day), ha='center', va='center', fontsize=6, color=text_color)

    ax.set_xlim(-0.2, ((30 + start_date.weekday()) // 7) + 1.2)
    ax.set_ylim(-0.2, 7)
    
    ax.set_aspect('equal')
    ax.axis('off')
    
    plt.title(title, pad=10)
    
    # Save to buffer
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=150)
    buf.seek(0)
    plt.close(fig)
    
    return buf.getvalue()
