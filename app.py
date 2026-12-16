
if r["accepted"]:
    tanaman, kondisi = r["label"].split(" - ", 1)

    # Satu kotak untuk hasil prediksi dan 3 tebakan teratas
    with st.container(border=True):
        msg = (
            f"### {tanaman.upper()} — {kondisi.upper()}\n"
            f"Keyakinan {r['confidence']*100:.1f}%"
        )

        (st.success if kondisi == "Sehat" else st.error)(msg)

        st.markdown("**3 Tebakan Teratas**")

        for nama, p in r["details"][0]["top3"]:
            col1, col2 = st.columns([4, 1])

            with col1:
                st.write(nama)

            with col2:
                st.write(f"**{p*100:.1f}%**")

            st.progress(min(max(p, 0.0), 1.0))

        if kondisi in INFO:
            st.info(INFO[kondisi])

else:
    st.warning(
        "### Tidak dikenali\n"
        "Foto ini bukan daun cabai, tomat, atau kentang, "
        "atau terlalu tidak jelas. Coba foto lebih dekat dengan latar polos."
    )

    with st.container(border=True):
        st.markdown("**3 Tebakan Teratas**")

        for nama, p in r["details"][0]["top3"]:
            col1, col2 = st.columns([4, 1])

            with col1:
                st.write(nama)

            with col2:
                st.write(f"**{p*100:.1f}%**")

            st.progress(min(max(p, 0.0), 1.0))
