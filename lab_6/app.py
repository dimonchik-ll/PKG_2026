import numpy as np
import streamlit as st

from model import create_letter_o
from scene import draw_projection, draw_scene
from transforms import rotation_matrix, scaling_matrix, transform_vertices, translation_matrix


def input_coordinates(label: str, defaults: tuple):
    st.markdown(label)
    columns = st.columns(3)
    values = []
    for column, axis, default in zip(columns, "XYZ", defaults):
        value = column.number_input(axis, value=float(default), min_value=-100.0,
                                    max_value=100.0, step=0.25, key=f"{label}_{axis}")
        values.append(value)
    return np.array(values)


st.set_page_config(page_title="Буква О · Лабораторная 6c", layout="wide")
st.title("Каркасная модель буквы «О»")
if "matrix" not in st.session_state:
    st.session_state.matrix = np.eye(4)

with st.sidebar:
    st.header("Преобразования")
    operation = st.radio("Операция", ("Масштабирование", "Перенос", "Вращение"))
    with st.form("parameters"):
        if operation == "Масштабирование":
            factors = input_coordinates("Коэффициенты по осям", (1, 1, 1))
        elif operation == "Перенос":
            offset = input_coordinates("Смещение по осям", (1, 0, 0))
        else:
            point = input_coordinates("Точка на оси", (0, 0, 0))
            direction = input_coordinates("Направление оси", (0, 0, 1))
            angle = st.number_input("Угол, °", value=45.0, step=5.0)

        apply = st.form_submit_button("Применить", type="primary")

    if apply:
        try:
            if operation == "Масштабирование":
                step_matrix = scaling_matrix(*factors)
            elif operation == "Перенос":
                step_matrix = translation_matrix(*offset)
            else:
                step_matrix = rotation_matrix(point, direction, angle)
            result = step_matrix @ st.session_state.matrix
            if np.isfinite(result).all() and np.max(np.abs(result)) < 1e12:
                st.session_state.matrix = result
            else:
                st.error("Выберите меньшие параметры. Получена слишком большая матрица.")
        except ValueError as error:
            st.error(str(error))

    if st.button("Сбросить преобразования"):
        st.session_state.matrix = np.eye(4)

    with st.expander("Ракурс камеры"):
        azimuth = st.slider("Азимут, °", -180, 180, -68)
        elevation = st.slider("Высота, °", -90, 90, 15)

vertices, edges = create_letter_o()
transformed = transform_vertices(vertices, st.session_state.matrix)
scene_column, matrix_column = st.columns((2, 1))
with scene_column:
    st.pyplot(draw_scene(transformed, edges, elevation, azimuth))
with matrix_column:
    st.subheader("Итоговая матрица")
    st.latex(r"M = \begin{bmatrix}" + r" \\ ".join(
        " & ".join(f"{value:.5g}" if abs(value) >= 1e-14 else "0" for value in row)
        for row in st.session_state.matrix
    ) + r"\end{bmatrix}")
    st.caption("Преобразования применяются последовательно в мировой системе координат. Масштабирование выполняется относительно её начала.")
    st.latex(r"p^{\prime} = M p")

st.subheader("Ортографические проекции")
for column, plane in zip(st.columns(3), ("Oxy", "Oxz", "Oyz")):
    with column:
        st.pyplot(draw_projection(transformed, edges, plane))
