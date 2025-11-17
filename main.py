
import csv
import configparser
from numpy import *
import numpy as np
from matplotlib import pyplot as plt
import sys
import smtplib, ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

# Read and parse the CSV data
def read_csv_data(file_name="snacks1.csv"):
    try:
        csvfile = open(file_name, newline='')
    except FileNotFoundError:
        print(f"Error: The file '{file_name}' was not found.")
        return None

    csvReader = csv.reader(csvfile, delimiter=",")
    employee_data = []
    for row in csvReader:
        outtimes = []
        for i in range(1, len(row), 2):
            try:
                start_time = int(row[i])
                end_time = int(row[i+1])
                outtimes.append((start_time, end_time))
            except (ValueError, IndexError):
                print(f"Warning: Skipping invalid data in row: {row}")
                continue

        if row:
            employee_data.append({row[0]: outtimes})

    return employee_data

# Generate the polar bar plot
def generate_plot(employee_name, outtimes, output_filename):
    bar_height = zeros([1440])

    timespan_label = [''] * 1440

    total_outtime = 0
    outtime_durations = []
    for start, end in outtimes:
        delta = end - start
        total_outtime += delta
        outtime_durations.append(delta)
        for i in range(start, end + 1):
            bar_height[i] = delta
        timespan_label[(start + end) // 2] = f"{delta} min"

    fig = plt.figure(figsize=(6, 6))
    ax = fig.add_subplot(111, projection='polar')
    ax.grid(False)
    ax.spines['polar'].set_visible(True)
    ax.set_yticklabels([])

    time_label = ["0:00", "3:00", "6:00", "9:00", "12:00", "15:00", "18:00", "21:00"]
    lines, labels = plt.thetagrids(range(0, 360, 45), time_label)
    plt.title("EBM Snacks App\nRiver, Date: 6th Feb, 2020", pad=20)

    textstr = f"Total out time = {total_outtime} min, {len(outtimes)} times"
    plt.gcf().text(0.3, 0.02, textstr, fontsize=14)

    theta = np.arange(0, 2 * np.pi, 2 * np.pi / 1440)
    width = (2 * np.pi) / 1440

    bars = ax.bar(theta, bar_height, width=width, bottom=0.0, alpha=0.8)

    if outtime_durations:
        ax.set_ylim(0, min(outtime_durations))
        rotations = np.rad2deg(theta)
        for x, bar, rotation, label in zip(theta, bars, rotations, timespan_label):
            if label:
                ax.text(x, min(outtime_durations) - 0.9, label,
                        ha='left', va='center', rotation=rotation, rotation_mode="anchor")

    plt.savefig(output_filename)
    plt.close(fig)

# Send the plot via email
def send_email(attachment_filename, config):
    if not config.has_section('email'):
        print("Error: 'email' section not found in config.ini. Please check your configuration file.")
        return

    try:
        smtp_server = config.get('email', 'smtp_server')
        port = config.getint('email', 'port')
        sender_email = config.get('email', 'sender_email')
        receiver_email = config.get('email', 'receiver_email')
        password = config.get('email', 'password')
    except (configparser.NoOptionError, configparser.NoSectionError) as e:
        print(f"Error reading configuration file: {e}")
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = "EBM Snacks Report"
    message["From"] = sender_email
    message["To"] = receiver_email

    text = "Please find the attached EBM snacks report."
    part1 = MIMEText(text, "plain")
    message.attach(part1)

    try:
        with open(attachment_filename, "rb") as attachment:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.read())
    except FileNotFoundError:
        print(f"Error: Attachment file '{attachment_filename}' not found.")
        return

    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f"attachment; filename= {attachment_filename}")
    message.attach(part)

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL(smtp_server, port, context=context) as server:
            server.login(sender_email, password)
            server.sendmail(sender_email, receiver_email, message.as_string())
        print("Email sent successfully!")
    except smtplib.SMTPAuthenticationError:
        print("Error: SMTP authentication failed. Please check your email and password.")
    except Exception as e:
        print(f"Error sending email: {e}")

# Main execution
if __name__ == "__main__":
    config = configparser.ConfigParser()
    try:
        config.read('config.ini')
    except configparser.Error as e:
        print(f"Error reading config file: {e}")
        sys.exit(1)

    employee_data = read_csv_data()
    if employee_data:
        for datum in employee_data:
            for name, outtimes in datum.items():
                if outtimes:
                    output_filename = f"{name}.png"
                    generate_plot(name, outtimes, output_filename)
                    send_email(output_filename, config)
